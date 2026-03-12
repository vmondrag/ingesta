#!/usr/bin/env python3
from __future__ import annotations

import argparse
import glob as globmod
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


DOMAIN_RULES: List[Tuple[str, List[str]]] = [
    (
        "seismic_acquisition",
        [
            "BGPCOL",
            "SANDER",
            "G2SEISMIC",
            "MULTICLIENTE",
            "SEISMIC",
            "SISMIC",
            "SISMICA",
        ],
    ),
    (
        "onshore_geophysics",
        [
            "CARSON",
            "AEROGRAV",
            "AEROMAG",
            "AIRBORNE",
        ],
    ),
    (
        "terrestrial_geophysics",
        [
            "MAGNETOTELUR",
            "RESISTIV",
            "POLARIZACION",
            "GRAVIMET",
            "ELECTRIC",
            "ELECTROMAG",
        ],
    ),
    (
        "offshore_bathymetry",
        [
            "OFFSHORE",
            "BATIMETR",
            "DIMAR",
            "MULTIHAZ",
            "BACKSCATTER",
            "MARINO",
        ],
    ),
    (
        "well_drilling",
        [
            "CBM",
            "POZO",
            "PERFOR",
            "WELL",
            "SCHLUMB",
        ],
    ),
    (
        "geological_mapping",
        [
            "UPTC",
            "LITHOSPERA",
            "COGS",
            "UCALDAS",
            "UTKPITALGEO",
            "UNAL",
            "UTEXPLORASUR",
            "CARTOGRAF",
            "GEOLOG",
        ],
    ),
    (
        "geochemistry",
        [
            "GEOQUIM",
            "ROCK-EVAL",
            "BIOMARCAD",
            "KEROG",
            "TOC",
            "ROCA_FUENTE",
        ],
    ),
    (
        "generic",
        [
            "SGC",
            "EAFIT",
            "ECOPETROL",
            "UTINTERV",
            "ASSET_DB",
            "FONADE",
            "BASE_DE_DATOS",
        ],
    ),
]

DOMAIN_CHOICES = {
    "seismic_acquisition",
    "onshore_geophysics",
    "terrestrial_geophysics",
    "offshore_bathymetry",
    "well_drilling",
    "geological_mapping",
    "geochemistry",
    "generic",
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Classify contract directories by geoscience domain.")
    p.add_argument(
        "--list-file",
        default="/home/user/ingesta/LISTA_INGESTA_DIRECTORIOS.md",
        help="Text file with one directory path per line.",
    )
    p.add_argument(
        "--output-json",
        default="",
        help="Output JSON path (default: /home/user/ingesta/logs/clasificacion_contratos_<timestamp>.json).",
    )
    p.add_argument(
        "--no-scan",
        action="store_true",
        help="Do not walk directories to count files.",
    )
    p.add_argument(
        "--print-summary",
        action="store_true",
        help="Print compact summary to stdout.",
    )
    return p.parse_args()


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_paths(list_file: Path) -> Tuple[List[str], int]:
    if not list_file.exists():
        raise FileNotFoundError(f"List file not found: {list_file}")

    seen = set()
    ordered: List[str] = []
    duplicates = 0

    for raw_line in list_file.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line in seen:
            duplicates += 1
            continue
        seen.add(line)
        ordered.append(line)

    return ordered, duplicates


def parse_contract_id(contract_name: str) -> str:
    up = contract_name.upper()
    m = re.search(r"(\d{2,7})_(\d{4})", up)
    if m:
        return f"{m.group(1)}_{m.group(2)}"
    if up == "CBM":
        return "CBM"
    if up.startswith("MULTICLIENTE"):
        return "MULTICLIENTE"
    slug = re.sub(r"[^A-Z0-9]+", "_", up).strip("_")
    return slug[:40] if slug else "UNKNOWN"


def classify_domain(contract_name: str, full_path: Path) -> Tuple[str, str]:
    haystack = f"{contract_name.upper()} {str(full_path).upper()}"
    for domain, keywords in DOMAIN_RULES:
        for kw in keywords:
            if kw in haystack:
                return domain, f"keyword:{kw}"
    return "generic", "fallback:generic"


# ---------------------------------------------------------------------------
# Contract lifecycle mapping (ADM/ subdirectories)
# ---------------------------------------------------------------------------
CONTRACT_LIFECYCLE_MAP: Dict[str, str] = {
    "1-estudio de conveniencia y oportunidad": "pre_contractual",
    "1-estudio de conveniencia": "pre_contractual",
    "2-eset": "pre_contractual",
    "3-viabilidad juridica": "pre_contractual",
    "4-contrato": "suscripcion_ejecucion",
    "5-balance": "ejecucion",
    "6-paz y salvo": "cierre",
}

# Regex patterns to detect ontology class from filename
FILENAME_ONTOLOGY_PATTERNS: List[Tuple[str, str]] = [
    (r"minuta|contrato_principal", "Contract"),
    (r"resolucion|acto_administrativo", "Resolution"),
    (r"poliza|garantia", "PolicyDocument"),
    (r"acta.*inicio", "MinutesDocument"),
    (r"otrosi|adicion|modificacion", "Addendum"),
    (r"cesion|transferencia", "AssignmentAct"),
    (r"prorroga|extension", "ExtensionAct"),
    (r"suspension", "SuspensionAct"),
    (r"terminacion|liquidacion|acta.*final", "TerminationAct"),
    (r"paz.*salvo", "ContractDocument"),
    (r"terminos.*referencia|tdr|pliego", "AnnexDocument"),
    (r"estudio.*conveniencia|estudio.*previo", "ContractDocument"),
    (r"viabilidad|concepto.*juridico", "LegalInstrument"),
    (r"evaluacion.*tecnica|eset", "ContractDocument"),
    (r"convenio|acuerdo", "Agreement"),
    (r"acta", "MinutesDocument"),
]


def classify_ontology_class(filename_lower: str) -> Optional[str]:
    """Classify a filename into a BIEN ontology class."""
    for pattern, ont_class in FILENAME_ONTOLOGY_PATTERNS:
        if re.search(pattern, filename_lower):
            return ont_class
    return None


def parse_contract_type(contract_name: str) -> str:
    """Extract contract type prefix (CT, CTI, CVD, CVM) from folder name."""
    m = re.search(r"_(CT|CTI|CVD|CVM)_", contract_name.upper())
    return m.group(1) if m else ""


def parse_operator(contract_name: str) -> str:
    """Extract operator from the last segment of contract folder name."""
    parts = contract_name.split("_")
    if len(parts) >= 6:
        # ORGANIZADO_035_2008_CT_ANH_CARSON -> CARSON
        return parts[-1]
    return ""


def scan_adm_structure(base: Path) -> Dict[str, object]:
    """Scan ADM/ subdirectory and classify documents by contract lifecycle phase."""
    adm_path = base / "ADM"
    result: Dict[str, object] = {
        "has_adm": adm_path.is_dir(),
        "pre_contractual_count": 0,
        "suscripcion_ejecucion_count": 0,
        "ejecucion_count": 0,
        "cierre_count": 0,
        "adm_pdfs_total": 0,
        "detected_classes": [],
        "phase_breakdown": {},
    }
    if not result["has_adm"]:
        return result

    detected_classes: List[str] = []
    phase_breakdown: Dict[str, int] = {}

    for entry in sorted(adm_path.iterdir()):
        if not entry.is_dir():
            continue
        subdir_lower = entry.name.lower()

        # Match to lifecycle phase
        phase = "ejecucion"  # default
        for pattern, mapped_phase in CONTRACT_LIFECYCLE_MAP.items():
            if subdir_lower.startswith(pattern) or pattern in subdir_lower:
                phase = mapped_phase
                break

        # Count PDFs in this subdirectory
        pdfs = list(entry.rglob("*.[pP][dD][fF]"))
        pdf_count = len(pdfs)
        phase_key = f"{phase}_count"
        if phase_key in result:
            result[phase_key] = int(result[phase_key]) + pdf_count
        result["adm_pdfs_total"] = int(result["adm_pdfs_total"]) + pdf_count
        phase_breakdown[entry.name] = pdf_count

        # Detect ontology classes by filename
        for pdf in pdfs:
            fname_lower = pdf.name.lower()
            ont_class = classify_ontology_class(fname_lower)
            if ont_class and ont_class not in detected_classes:
                detected_classes.append(ont_class)

    result["detected_classes"] = detected_classes
    result["phase_breakdown"] = phase_breakdown
    return result


def empty_counts() -> Dict[str, int]:
    return {
        "content_md": 0,
        "metadata_json": 0,
        "gis_files": 0,
        "well_log_md": 0,
        "plain_md": 0,
    }


def scan_counts(base: Path) -> Dict[str, int]:
    counts = empty_counts()
    for p in base.rglob("*"):
        if not p.is_file():
            continue
        lower_name = p.name.lower()
        suffix = p.suffix.lower()
        if lower_name.endswith(".content.md"):
            counts["content_md"] += 1
        elif lower_name.endswith(".metadata.json"):
            counts["metadata_json"] += 1
        elif lower_name.endswith("_metadata.md"):
            counts["well_log_md"] += 1
        elif suffix == ".md":
            counts["plain_md"] += 1

        if suffix in {".shp", ".shx", ".dbf", ".prj"}:
            counts["gis_files"] += 1

    return counts


def build_contract_record(path_text: str, no_scan: bool) -> Dict[str, object]:
    p = Path(path_text)
    exists = p.exists() and p.is_dir()
    contract_name = p.name
    contract_id = parse_contract_id(contract_name)
    domain, domain_reason = classify_domain(contract_name, p)
    if domain not in DOMAIN_CHOICES:
        domain = "generic"
        domain_reason = "fallback:invalid_domain"

    if not exists or no_scan:
        counts = empty_counts()
        adm_structure: Dict[str, object] = {"has_adm": False}
    else:
        counts = scan_counts(p)
        adm_structure = scan_adm_structure(p)

    tier = 1 if counts["content_md"] > 0 else 2

    # Extract contract metadata from folder name
    contract_type = parse_contract_type(contract_name)
    operator = parse_operator(contract_name)

    return {
        "path": str(p),
        "contract_name": contract_name,
        "contract_id": contract_id,
        "contract_type": contract_type,
        "operator": operator,
        "exists": exists,
        "domain": domain,
        "domain_reason": domain_reason,
        "tier": tier,
        "counts": counts,
        "adm_structure": adm_structure,
    }


def summarize(records: Iterable[Dict[str, object]]) -> Dict[str, object]:
    by_domain = Counter()
    by_tier = Counter()
    total_content = 0
    total_metadata = 0
    total_gis = 0
    total_well_logs = 0
    total_plain_md = 0
    existing = 0
    # ADM totals
    contracts_with_adm = 0
    total_adm_pdfs = 0
    all_detected_classes: Counter = Counter()

    for rec in records:
        domain = str(rec["domain"])
        tier = str(rec["tier"])
        counts = rec["counts"]
        if not isinstance(counts, dict):
            continue
        if rec.get("exists"):
            existing += 1
        by_domain[domain] += 1
        by_tier[tier] += 1
        total_content += int(counts.get("content_md", 0))
        total_metadata += int(counts.get("metadata_json", 0))
        total_gis += int(counts.get("gis_files", 0))
        total_well_logs += int(counts.get("well_log_md", 0))
        total_plain_md += int(counts.get("plain_md", 0))

        # ADM structure
        adm = rec.get("adm_structure", {})
        if isinstance(adm, dict) and adm.get("has_adm"):
            contracts_with_adm += 1
            total_adm_pdfs += int(adm.get("adm_pdfs_total", 0))
            for cls in adm.get("detected_classes", []):
                all_detected_classes[cls] += 1

    return {
        "contracts_total": sum(by_domain.values()),
        "contracts_existing": existing,
        "domain_distribution": dict(by_domain),
        "tier_distribution": dict(by_tier),
        "totals": {
            "content_md": total_content,
            "metadata_json": total_metadata,
            "gis_files": total_gis,
            "well_log_md": total_well_logs,
            "plain_md": total_plain_md,
        },
        "adm_totals": {
            "contracts_with_adm": contracts_with_adm,
            "total_adm_pdfs": total_adm_pdfs,
            "detected_ontology_classes": dict(all_detected_classes),
        },
    }


def main() -> None:
    args = parse_args()
    list_file = Path(args.list_file)
    paths, duplicates = load_paths(list_file)

    records = [build_contract_record(path_text, args.no_scan) for path_text in paths]

    payload = {
        "generated_at": now_utc_iso(),
        "list_file": str(list_file),
        "duplicates_skipped": duplicates,
        "contracts": records,
        "summary": summarize(records),
    }

    if args.output_json:
        out = Path(args.output_json)
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = Path(f"/home/user/ingesta/logs/clasificacion_contratos_{stamp}.json")

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Clasificacion generada: {out}")
    if args.print_summary:
        summary = payload["summary"]
        print("Resumen:")
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
