#!/usr/bin/env python3
"""Fase 3b: Genera staging y manifiestos para documentos contractuales (ADM/ y TR/).

Lee la salida de detect_contract_structure.py (Fase 0) y los .content.md existentes
en F-DATA-UNIFICADO, genera archivos .contractual.txt y .tr.txt listos para ingesta,
y produce manifiestos CSV.

Uso:
    python generate_contractual_staging.py \
        --structures logs/contract_structures_XXXX.json \
        --output-dir /home/user/ingesta/staging/docs_contractual \
        --manifest-dir /home/user/ingesta/manifests
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def load_keywords_config(config_path: str = "") -> Dict[str, Any]:
    if not config_path:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config",
            "contract_keywords.json",
        )
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def classify_ontology_class(
    filename: str,
    path: str,
    patterns: Dict[str, str],
) -> str:
    """Clasifica un documento en una clase ontologica BIEN por nombre de archivo."""
    fname_lower = filename.lower()
    path_lower = path.lower()
    combined = fname_lower + " " + path_lower

    for pattern, ont_class in patterns.items():
        if re.search(pattern, combined):
            return ont_class
    return "ContractDocument"  # Default para docs en ADM/


def score_contract_value(
    filename: str,
    path: str,
    subfolder_bonus: int,
    config: Dict[str, Any],
) -> Tuple[int, str]:
    """Calcula el score de valor contractual de un documento."""
    score = 2  # Base: esta en ADM/ o TR/
    score += subfolder_bonus

    fname_lower = filename.lower()

    # Keywords de alto valor (+5)
    for kw in config.get("contract_high_keywords", []):
        if kw in fname_lower:
            score += 5
            break

    # Keywords juridico-legales (+4)
    for kw in config.get("contract_legal_keywords", []):
        if kw in fname_lower:
            score += 4
            break

    # Keywords de soporte (+2)
    for kw in config.get("contract_support_keywords", []):
        if kw in fname_lower:
            score += 2
            break

    # Keywords de bajo valor (-2)
    for kw in config.get("contract_low_keywords", []):
        if kw in fname_lower:
            score -= 2
            break

    return max(score, 0), fname_lower


def generate_doc_id(source_path: str) -> str:
    """Genera un doc_id determinista (MD5) a partir de la ruta fuente."""
    return hashlib.md5(source_path.encode("utf-8")).hexdigest()


def read_content_md(content_md_path: str) -> str:
    """Lee un archivo .content.md y retorna su contenido."""
    try:
        with open(content_md_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def find_content_md_files(directory: str) -> List[str]:
    """Encuentra todos los .content.md dentro de un directorio recursivamente."""
    import glob
    return sorted(glob.glob(os.path.join(directory, "**", "*.content.md"), recursive=True))


def build_staging_header(
    doc_type: str,
    collection: str,
    contract_id: str,
    contract_type: str,
    contract_type_ontology: str,
    operator: str,
    authority: str,
    domain: str,
    ontology_class: str,
    contract_lifecycle: str,
    source_dir_type: str,
    source_subfolder: str,
    source_path: str,
) -> str:
    """Construye el header YAML del archivo de staging."""
    lines = [
        "---",
        f"doc_type: {doc_type}",
        f"collection: {collection}",
        f'contract_id: "{contract_id}"',
        f'contract_type: "{contract_type}"',
        f'contract_type_ontology: "{contract_type_ontology}"',
        f'operator: "{operator}"',
        f'authority: "{authority}"',
        f'domain: "{domain}"',
        f'ontology_class: "{ontology_class}"',
        f'contract_lifecycle: "{contract_lifecycle}"',
        f'source_dir_type: "{source_dir_type}"',
        f'source_subfolder: "{source_subfolder}"',
        f'source_path: "{source_path}"',
        f'generated_at: "{datetime.now(timezone.utc).isoformat()}"',
        "---",
        "",
    ]
    return "\n".join(lines)


def generate_staging_file(
    content: str,
    ontology_class: str,
    contract_info: Dict[str, Any],
    source_dir_type: str,
    source_subfolder: str,
    source_path: str,
    contract_lifecycle: str,
    output_dir: str,
    collection: str,
) -> Optional[str]:
    """Genera un archivo de staging .contractual.txt o .tr.txt.

    Returns: ruta del archivo generado, o None si el contenido es muy corto.
    """
    # Filtrar documentos vacios o muy cortos
    if len(content.strip()) < 100:
        return None

    doc_type = "docs_contractual" if source_dir_type == "ADM" else "docs_contractual_tr"
    ext = ".contractual.txt" if source_dir_type == "ADM" else ".tr.txt"

    # Nombre de archivo de staging
    base_name = os.path.splitext(os.path.basename(source_path))[0]
    # Limpiar caracteres problematicos
    safe_name = re.sub(r"[^\w\-.]", "_", base_name)
    staging_name = f"{contract_info['contract_id']}_{safe_name}{ext}"
    staging_path = os.path.join(output_dir, staging_name)

    header = build_staging_header(
        doc_type=doc_type,
        collection=collection,
        contract_id=contract_info["contract_id"],
        contract_type=contract_info["contract_type"],
        contract_type_ontology=contract_info["contract_type_ontology"],
        operator=contract_info["operator"],
        authority=contract_info["authority"],
        domain=contract_info.get("domain", "contractual"),
        ontology_class=ontology_class,
        contract_lifecycle=contract_lifecycle,
        source_dir_type=source_dir_type,
        source_subfolder=source_subfolder,
        source_path=source_path,
    )

    # Titulo del documento
    if source_dir_type == "TR":
        title = f"# Terminos de Referencia — Contrato {contract_info['contract_id']}"
    else:
        title = f"# Documento Contractual: {ontology_class} — Contrato {contract_info['contract_id']}"

    full_content = header + title + "\n\n" + content

    os.makedirs(output_dir, exist_ok=True)
    with open(staging_path, "w", encoding="utf-8") as f:
        f.write(full_content)

    return staging_path


def process_contract(
    contract: Dict[str, Any],
    config: Dict[str, Any],
    staging_dir_adm: str,
    staging_dir_tr: str,
    min_contract_value: int,
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    """Procesa un contrato y genera staging para ADM/ y TR/.

    Returns: (adm_manifest_rows, tr_manifest_rows)
    """
    contract_path = contract["contract_path"]
    contract_id = contract["contract_id"]
    ont_patterns = config.get("filename_to_ontology_class", {})

    contract_info = {
        "contract_id": contract_id,
        "contract_type": contract["contract_type"],
        "contract_type_ontology": contract["contract_type_ontology"],
        "operator": contract["operator"],
        "authority": contract["authority"],
        "domain": "contractual",
    }

    adm_rows: List[Dict[str, str]] = []
    tr_rows: List[Dict[str, str]] = []

    # 1. Procesar ADM/
    if contract["has_adm"]:
        adm_path = os.path.join(contract_path, "ADM")
        for sf_info in contract["adm"]["subfolders"]:
            sf_name = sf_info["name"]
            sf_phase = sf_info["phase"]
            sf_bonus = sf_info["bonus"]
            sf_full = os.path.join(adm_path, sf_name)

            content_files = find_content_md_files(sf_full)
            for cm_path in content_files:
                filename = os.path.basename(cm_path)
                # Remontar al PDF original (quitar .content.md)
                source_pdf = cm_path.replace(".content.md", "")

                # Scoring
                cv_score, _ = score_contract_value(filename, cm_path, sf_bonus, config)
                if cv_score < min_contract_value:
                    continue

                # Clasificar
                ontology_class = classify_ontology_class(filename, cm_path, ont_patterns)

                # Leer contenido
                content = read_content_md(cm_path)

                # Generar staging
                staged = generate_staging_file(
                    content=content,
                    ontology_class=ontology_class,
                    contract_info=contract_info,
                    source_dir_type="ADM",
                    source_subfolder=sf_name,
                    source_path=cm_path,
                    contract_lifecycle=sf_phase,
                    output_dir=staging_dir_adm,
                    collection="docs_contractual",
                )

                if staged:
                    adm_rows.append({
                        "doc_id": generate_doc_id(cm_path),
                        "source_path": cm_path,
                        "staged_path": staged,
                        "collection": "docs_contractual",
                        "doc_type": "docs_contractual",
                        "variant": "compact",
                        "contract": contract["folder_name"],
                        "contract_id": contract_id,
                        "domain": "contractual",
                        "ontology_class": ontology_class,
                        "contract_lifecycle": sf_phase,
                        "contract_type": contract["contract_type"],
                        "contract_value": str(cv_score),
                    })

    # 2. Procesar TR/
    if contract["has_tr"]:
        tr_path = os.path.join(contract_path, "TR")
        content_files = find_content_md_files(tr_path)
        for cm_path in content_files:
            filename = os.path.basename(cm_path)
            content = read_content_md(cm_path)

            staged = generate_staging_file(
                content=content,
                ontology_class="AnnexDocument",
                contract_info=contract_info,
                source_dir_type="TR",
                source_subfolder="TR",
                source_path=cm_path,
                contract_lifecycle="pre_contractual",
                output_dir=staging_dir_tr,
                collection="docs_contractual_tr",
            )

            if staged:
                tr_rows.append({
                    "doc_id": generate_doc_id(cm_path),
                    "source_path": cm_path,
                    "staged_path": staged,
                    "collection": "docs_contractual_tr",
                    "doc_type": "docs_contractual_tr",
                    "variant": "compact",
                    "contract": contract["folder_name"],
                    "contract_id": contract_id,
                    "domain": "contractual",
                    "ontology_class": "AnnexDocument",
                    "contract_lifecycle": "pre_contractual",
                    "contract_type": contract["contract_type"],
                    "contract_value": "8",
                })

    return adm_rows, tr_rows


def write_manifest(path: str, rows: List[Dict[str, str]]) -> None:
    """Escribe un manifiesto CSV."""
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fieldnames = [
        "doc_id", "source_path", "staged_path", "collection", "doc_type",
        "variant", "contract", "contract_id", "domain", "ontology_class",
        "contract_lifecycle", "contract_type", "contract_value",
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Fase 3b: Generar staging y manifiestos para documentos contractuales."
    )
    p.add_argument(
        "--structures", required=True,
        help="JSON de estructuras (salida de detect_contract_structure.py).",
    )
    p.add_argument(
        "--staging-dir",
        default="/home/user/ingesta/staging",
        help="Directorio base de staging.",
    )
    p.add_argument(
        "--manifest-dir",
        default="/home/user/ingesta/manifests",
        help="Directorio de manifiestos.",
    )
    p.add_argument(
        "--config", default="",
        help="Ruta a contract_keywords.json.",
    )
    p.add_argument(
        "--min-contract-value", type=int, default=3,
        help="Score minimo contractual para incluir un doc ADM/ (default: 3).",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    config = load_keywords_config(args.config)

    # Cargar estructuras
    with open(args.structures, "r", encoding="utf-8") as f:
        data = json.load(f)

    contracts = data["contracts"]
    print(f"Contratos a procesar: {len(contracts)}")

    staging_dir_adm = os.path.join(args.staging_dir, "docs_contractual")
    staging_dir_tr = os.path.join(args.staging_dir, "docs_contractual_tr")

    all_adm_rows: List[Dict[str, str]] = []
    all_tr_rows: List[Dict[str, str]] = []

    for contract in contracts:
        cid = contract["contract_id"]
        print(f"\n  Procesando {cid} ({contract['structure_type']})...")

        adm_rows, tr_rows = process_contract(
            contract=contract,
            config=config,
            staging_dir_adm=staging_dir_adm,
            staging_dir_tr=staging_dir_tr,
            min_contract_value=args.min_contract_value,
        )

        all_adm_rows.extend(adm_rows)
        all_tr_rows.extend(tr_rows)

        print(f"    ADM/ staging: {len(adm_rows)} archivos")
        print(f"    TR/  staging: {len(tr_rows)} archivos")

        # Detalle por clase ontologica
        if adm_rows:
            classes = {}
            for r in adm_rows:
                c = r["ontology_class"]
                classes[c] = classes.get(c, 0) + 1
            for c, n in sorted(classes.items()):
                print(f"      {c}: {n}")

    # Escribir manifiestos
    adm_manifest = os.path.join(args.manifest_dir, "docs_contractual_manifest.csv")
    tr_manifest = os.path.join(args.manifest_dir, "docs_contractual_tr_manifest.csv")

    write_manifest(adm_manifest, all_adm_rows)
    write_manifest(tr_manifest, all_tr_rows)

    print(f"\n--- Resumen ---")
    print(f"Total docs ADM/ staging: {len(all_adm_rows)}")
    print(f"Total docs TR/  staging: {len(all_tr_rows)}")
    print(f"Manifiesto ADM/: {adm_manifest}")
    print(f"Manifiesto TR/:  {tr_manifest}")

    # Estadisticas por fase
    phases = {}
    for r in all_adm_rows:
        p = r["contract_lifecycle"]
        phases[p] = phases.get(p, 0) + 1
    if phases:
        print(f"\nDistribucion por fase del ciclo contractual:")
        for p, n in sorted(phases.items()):
            print(f"  {p}: {n}")


if __name__ == "__main__":
    main()
