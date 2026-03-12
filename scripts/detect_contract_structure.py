#!/usr/bin/env python3
"""Fase 0: Detecta la estructura documental (ADM/INF/TR) de cada contrato.

Escanea los directorios de contratos y produce un JSON con:
- Tipo de estructura (standard, partial, flat)
- Subcarpetas ADM/ mapeadas a fases del ciclo contractual
- Conteo de documentos .content.md por directorio
- Metadatos extraidos del nombre de carpeta (contract_id, type, operator)

Uso:
    python detect_contract_structure.py --contracts-dir <dir>
    python detect_contract_structure.py --contracts-list pilot_contracts.txt
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def load_keywords_config(config_path: str = "") -> Dict[str, Any]:
    """Carga contract_keywords.json."""
    if not config_path:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config",
            "contract_keywords.json",
        )
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_contract_folder_name(folder_name: str) -> Dict[str, str]:
    """Extrae metadatos del nombre de carpeta ORGANIZADO_{num}_{year}_{type}_{auth}_{operator}.

    Tambien maneja nombres no estandar como MULTICLIENTE_xxx, BLOQUE_xxx, etc.
    """
    result = {
        "contract_id": "",
        "year": "",
        "contract_type": "",
        "authority": "",
        "operator": "",
        "folder_name": folder_name,
    }

    # Patron estandar: ORGANIZADO_{num}_{year}_{type}_{auth}_{operator}
    m = re.match(
        r"ORGANIZADO_(\d+)_(\d{4})_([A-Z]+)_([A-Z]+)_(.*)",
        folder_name,
    )
    if m:
        result["contract_id"] = f"{m.group(1)}_{m.group(2)}"
        result["year"] = m.group(2)
        result["contract_type"] = m.group(3)
        result["authority"] = m.group(4)
        result["operator"] = m.group(5)
        return result

    # Patron con doble contrato (FONADE): ORGANIZADO_{num1}_{year1}_{type1}_{auth1}_{op1}_{num2}_{year2}_{type2}...
    m = re.match(r"ORGANIZADO_(\d+)_(\d{4})_([A-Z]+)_", folder_name)
    if m:
        result["contract_id"] = f"{m.group(1)}_{m.group(2)}"
        result["year"] = m.group(2)
        result["contract_type"] = m.group(3)
        # Intentar extraer ANH como authority
        if "_ANH_" in folder_name:
            result["authority"] = "ANH"
        return result

    # Nombres no estandar
    for prefix in ("MULTICLIENTE_", "BLOQUE_", "SOL-", "CBM", "GIS", "BASE_DE_DATOS_"):
        if folder_name.startswith(prefix) or folder_name == prefix.rstrip("_"):
            result["contract_id"] = folder_name
            return result

    result["contract_id"] = folder_name
    return result


def map_subfolder_to_lifecycle(
    subfolder_name: str,
    adm_map: Dict[str, Dict[str, Any]],
    lifecycle_patterns: Dict[str, List[str]],
) -> Dict[str, Any]:
    """Mapea una subcarpeta de ADM/ a fase del ciclo contractual.

    Primero intenta match exacto en adm_subdirectory_map,
    luego match por patrones regex en lifecycle_patterns.
    """
    sf_lower = subfolder_name.lower().strip()

    # 1. Match exacto en mapa
    if sf_lower in adm_map:
        entry = adm_map[sf_lower]
        return {"phase": entry["phase"], "bonus": entry["bonus"], "match": "exact"}

    # 2. Sin el prefijo numerico: "4-Contrato" -> "contrato"
    name_part = re.sub(r"^\d+-\s*", "", sf_lower).strip()
    if name_part in adm_map:
        entry = adm_map[name_part]
        return {"phase": entry["phase"], "bonus": entry["bonus"], "match": "stripped"}

    # 3. Match por patrones regex
    for phase, patterns in lifecycle_patterns.items():
        for pat in patterns:
            if re.search(pat, name_part):
                bonus = 2  # Default bonus para match por patron
                return {"phase": phase, "bonus": bonus, "match": f"pattern:{pat}"}

    # 4. Default conservador
    return {"phase": "ejecucion", "bonus": 0, "match": "default"}


def count_content_files(directory: str) -> int:
    """Cuenta archivos .content.md recursivamente."""
    return len(glob.glob(os.path.join(directory, "**", "*.content.md"), recursive=True))


def count_pdf_files(directory: str) -> int:
    """Cuenta archivos PDF recursivamente (case insensitive)."""
    count = len(glob.glob(os.path.join(directory, "**", "*.pdf"), recursive=True))
    count += len(glob.glob(os.path.join(directory, "**", "*.PDF"), recursive=True))
    return count


def scan_adm_structure(
    adm_path: str,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """Escanea ADM/ y clasifica documentos por fase del ciclo contractual."""
    adm_map = config.get("adm_subdirectory_map", {})
    lifecycle_patterns = config.get("lifecycle_patterns", {})

    result: Dict[str, Any] = {
        "subfolders": [],
        "phase_counts": {
            "pre_contractual": 0,
            "suscripcion": 0,
            "suscripcion_ejecucion": 0,
            "ejecucion": 0,
            "cierre": 0,
        },
        "total_content_md": 0,
        "total_pdfs": 0,
    }

    if not os.path.isdir(adm_path):
        return result

    for entry in sorted(os.listdir(adm_path)):
        full = os.path.join(adm_path, entry)
        if not os.path.isdir(full):
            continue

        mapping = map_subfolder_to_lifecycle(entry, adm_map, lifecycle_patterns)
        content_count = count_content_files(full)
        pdf_count = count_pdf_files(full)

        subfolder_info = {
            "name": entry,
            "phase": mapping["phase"],
            "bonus": mapping["bonus"],
            "match_type": mapping["match"],
            "content_md_count": content_count,
            "pdf_count": pdf_count,
        }
        result["subfolders"].append(subfolder_info)

        phase = mapping["phase"]
        if phase in result["phase_counts"]:
            result["phase_counts"][phase] += content_count
        result["total_content_md"] += content_count
        result["total_pdfs"] += pdf_count

    return result


def detect_structure(contract_path: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Detecta la estructura completa de un contrato."""
    folder_name = os.path.basename(contract_path.rstrip("/"))
    meta = parse_contract_folder_name(folder_name)

    # Detectar presencia de ADM/INF/TR
    has_adm = os.path.isdir(os.path.join(contract_path, "ADM"))
    has_inf = os.path.isdir(os.path.join(contract_path, "INF"))
    has_tr = os.path.isdir(os.path.join(contract_path, "TR"))

    # Tipo de estructura
    if has_adm and has_inf:
        structure_type = "standard"
    elif has_adm or has_inf or has_tr:
        structure_type = "partial"
    else:
        structure_type = "flat"

    # Escanear ADM/
    adm_info = scan_adm_structure(
        os.path.join(contract_path, "ADM"), config
    )

    # Contar documentos INF/ y TR/
    inf_content_count = 0
    inf_pdf_count = 0
    if has_inf:
        inf_path = os.path.join(contract_path, "INF")
        inf_content_count = count_content_files(inf_path)
        inf_pdf_count = count_pdf_files(inf_path)

    tr_content_count = 0
    tr_pdf_count = 0
    if has_tr:
        tr_path = os.path.join(contract_path, "TR")
        tr_content_count = count_content_files(tr_path)
        tr_pdf_count = count_pdf_files(tr_path)

    # Contract type ontology
    ct_prefixes = config.get("contract_type_prefixes", {})
    ct_ontology = ct_prefixes.get(meta["contract_type"], "Unknown")

    return {
        "contract_path": contract_path,
        "folder_name": folder_name,
        "contract_id": meta["contract_id"],
        "year": meta["year"],
        "contract_type": meta["contract_type"],
        "contract_type_ontology": ct_ontology,
        "authority": meta["authority"],
        "operator": meta["operator"],
        "structure_type": structure_type,
        "has_adm": has_adm,
        "has_inf": has_inf,
        "has_tr": has_tr,
        "adm": adm_info,
        "inf": {
            "content_md_count": inf_content_count,
            "pdf_count": inf_pdf_count,
        },
        "tr": {
            "content_md_count": tr_content_count,
            "pdf_count": tr_pdf_count,
        },
        "total_content_md": (
            adm_info["total_content_md"] + inf_content_count + tr_content_count
        ),
    }


def find_contract_dirs(base_dir: str) -> List[str]:
    """Lista directorios de contratos dentro de un directorio base."""
    dirs = []
    for entry in sorted(os.listdir(base_dir)):
        full = os.path.join(base_dir, entry)
        if os.path.isdir(full) and not entry.startswith("."):
            dirs.append(full)
    return dirs


def load_contracts_list(list_path: str) -> List[str]:
    """Carga lista de rutas de contratos desde un archivo de texto."""
    paths = []
    with open(list_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                paths.append(line)
    return paths


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Fase 0: Detectar estructura documental ADM/INF/TR de contratos."
    )
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--contracts-dir",
        help="Directorio base que contiene subdirectorios de contratos.",
    )
    group.add_argument(
        "--contracts-list",
        help="Archivo de texto con rutas de contratos (una por linea).",
    )
    p.add_argument(
        "--config",
        default="",
        help="Ruta a contract_keywords.json (default: config/contract_keywords.json).",
    )
    p.add_argument(
        "--output",
        default="",
        help="Ruta de salida JSON (default: logs/contract_structures_{timestamp}.json).",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    config = load_keywords_config(args.config)

    # Obtener lista de contratos
    if args.contracts_dir:
        contract_paths = find_contract_dirs(args.contracts_dir)
    else:
        contract_paths = load_contracts_list(args.contracts_list)

    print(f"Contratos a analizar: {len(contract_paths)}")

    # Escanear cada contrato
    results = []
    for path in contract_paths:
        if not os.path.isdir(path):
            print(f"  SKIP (no existe): {path}")
            continue
        print(f"  Analizando: {os.path.basename(path)} ...", end=" ")
        info = detect_structure(path, config)
        results.append(info)
        print(
            f"[{info['structure_type']}] "
            f"ADM={info['adm']['total_content_md']} "
            f"INF={info['inf']['content_md_count']} "
            f"TR={info['tr']['content_md_count']}"
        )

    # Estadisticas
    stats = {
        "total_contracts": len(results),
        "standard": sum(1 for r in results if r["structure_type"] == "standard"),
        "partial": sum(1 for r in results if r["structure_type"] == "partial"),
        "flat": sum(1 for r in results if r["structure_type"] == "flat"),
        "total_adm_docs": sum(r["adm"]["total_content_md"] for r in results),
        "total_inf_docs": sum(r["inf"]["content_md_count"] for r in results),
        "total_tr_docs": sum(r["tr"]["content_md_count"] for r in results),
    }

    # Salida
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    if args.output:
        output_path = args.output
    else:
        output_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "logs",
            f"contract_structures_{ts}.json",
        )

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stats": stats,
        "contracts": results,
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n--- Resumen ---")
    print(f"Total contratos: {stats['total_contracts']}")
    print(f"  Standard (ADM+INF): {stats['standard']}")
    print(f"  Partial: {stats['partial']}")
    print(f"  Flat: {stats['flat']}")
    print(f"Total docs ADM/: {stats['total_adm_docs']}")
    print(f"Total docs INF/: {stats['total_inf_docs']}")
    print(f"Total docs TR/:  {stats['total_tr_docs']}")
    print(f"Salida: {output_path}")


if __name__ == "__main__":
    main()
