#!/usr/bin/env python3
"""Identify high-value PDF documents per contract for deep RAG analysis.

Scans contract directories in /mnt/FDATA/F-DATA-PDF/ using *.metadata.json
files (since original PDFs are not stored there), scores each document by
informational value, and maps paths to original PDFs in /mnt/RepositorioGG/.

Outputs:
  - key_pdfs_by_contract.csv           (full ranking per contract)
  - vision_candidates_prioritized.csv  (vision-required sorted by value)
  - rag_training_priority.json         (top documents for RAG enrichment)
  - vision_candidates_paths.txt        (PDF paths for VLLM pipeline)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Path mapping: F-DATA-PDF (metadata) <-> RepositorioGG (original PDFs)
# ---------------------------------------------------------------------------
FDATA_PREFIX = "/mnt/FDATA/F-DATA-PDF/"
REPO_PREFIX = "/mnt/RepositorioGG/Contratos VT/"

# ---------------------------------------------------------------------------
# Scoring keywords
# ---------------------------------------------------------------------------
HIGH_VALUE_KEYWORDS = [
    "informe_final", "informe_ejecutivo", "informe_tecnico",
    "resultado", "interpretacion", "interpretación",
    "analisis", "análisis", "estudio", "evaluacion", "evaluación",
    "sintesis", "síntesis", "resumen_ejecutivo",
    "interpreport", "final_report", "executive",
]

MEDIUM_VALUE_KEYWORDS = [
    "informe", "reporte", "report", "memoria", "documento",
    "capitulo", "capítulo", "anexo", "apendice", "apéndice",
]

VISUAL_KEYWORDS = [
    "figura", "mapa", "seccion", "sección", "perfil",
    "lamina", "lámina", "grafica", "gráfica", "tabla",
    "transect", "cross", "plano", "planos", "columna",
    "figure", "map", "section", "profile",
]

LOW_VALUE_KEYWORDS = [
    "acta", "factura", "poliza", "póliza", "certificado",
    "contrato", "convenio", "resolucion", "resolución",
    "otrosí", "otrosi", "garantia", "garantía",
    "paz_y_salvo", "paz y salvo", "liquidacion", "liquidación",
    "eset", "viabilidad",
]

DIR_VALUE: Dict[str, int] = {
    "inf": 5, "informes": 5, "tr": 4, "trabajos": 4,
    "estudios": 4, "gis": 3, "las": 3, "datos": 3,
    "doc": 2, "documentos": 2, "admin": -2, "adm": -2,
    "administrativo": -2, "legal": -2, "juridico": -2,
    "correspondencia": -3, "financiero": -3,
}

# ---------------------------------------------------------------------------
# Contract value scoring keywords (3rd scoring dimension)
# ---------------------------------------------------------------------------
CONTRACT_HIGH_KEYWORDS = [
    "minuta", "contrato_principal", "convenio", "acuerdo",
    "objeto_contractual", "clausula", "obligacion",
]

CONTRACT_LEGAL_KEYWORDS = [
    "otrosi", "adicion", "cesion", "prorroga", "suspension",
    "terminacion", "liquidacion", "resolucion", "adjudicacion",
]

CONTRACT_SUPPORT_KEYWORDS = [
    "acta_inicio", "acta_cierre", "informe_cumplimiento",
    "informe_ejecucion", "balance", "seguimiento",
]

CONTRACT_LOW_KEYWORDS = [
    "factura", "recibo", "formato_vacio", "caratula",
    "indice", "tabla_contenido", "memorando_interno",
]

CONTRACT_DIR_VALUE: Dict[str, int] = {
    "4-contrato": 5,
    "6-paz y salvo": 4,
    "1-estudio de conveniencia": 3,
    "2-eset": 3,
    "3-viabilidad juridica": 3,
    "5-balance": 3,
}

CONTRACT_LIFECYCLE_MAP: Dict[str, str] = {
    "1-estudio de conveniencia": "pre_contractual",
    "2-eset": "pre_contractual",
    "3-viabilidad juridica": "pre_contractual",
    "4-contrato": "suscripcion_ejecucion",
    "5-balance": "ejecucion",
    "6-paz y salvo": "cierre",
}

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


def _classify_ontology_class(name_lower: str, path_lower: str) -> Optional[str]:
    """Map filename/path to BIEN ontology class."""
    search_text = f"{name_lower} {path_lower}"
    for pattern, ont_class in FILENAME_ONTOLOGY_PATTERNS:
        if re.search(pattern, search_text):
            return ont_class
    return None


def _classify_lifecycle_phase(path_lower: str) -> str:
    """Determine contract lifecycle phase from path."""
    for subdir_pattern, phase in CONTRACT_LIFECYCLE_MAP.items():
        if subdir_pattern in path_lower:
            return phase
    if "/adm/" in path_lower:
        return "ejecucion"
    return ""


def _score_contract_value(path: str, filename: str) -> Tuple[int, List[str], Optional[str], str]:
    """Third scoring axis: contractual value of the document.

    Returns (score, reasons, ontology_class, lifecycle_phase).
    """
    score = 0
    reasons: List[str] = []
    path_lower = path.lower()
    name_lower = filename.lower()

    # 1. Is it in ADM/ ?
    if "/adm/" in path_lower:
        score += 2
        reasons.append("dir:ADM")
        # Subdirectory bonus
        for subdir, bonus in CONTRACT_DIR_VALUE.items():
            if subdir in path_lower:
                score += bonus
                reasons.append(f"contract_subdir:{subdir}(+{bonus})")
                break

    # 2. High-value contract keywords (+5)
    for kw in CONTRACT_HIGH_KEYWORDS:
        if kw in name_lower or kw in path_lower:
            score += 5
            reasons.append(f"contract_high:{kw}")
            break

    # 3. Legal keywords (+4)
    for kw in CONTRACT_LEGAL_KEYWORDS:
        if kw in name_lower or kw in path_lower:
            score += 4
            reasons.append(f"contract_legal:{kw}")
            break

    # 4. Support keywords (+2)
    for kw in CONTRACT_SUPPORT_KEYWORDS:
        if kw in name_lower or kw in path_lower:
            score += 2
            reasons.append(f"contract_support:{kw}")
            break

    # 5. Low-value penalty (-2)
    for kw in CONTRACT_LOW_KEYWORDS:
        if kw in name_lower:
            score -= 2
            reasons.append(f"contract_low:{kw}")
            break

    # Classify ontology class and lifecycle
    ontology_class = _classify_ontology_class(name_lower, path_lower)
    lifecycle = _classify_lifecycle_phase(path_lower)
    if ontology_class:
        reasons.append(f"ont_class:{ontology_class}")

    return max(score, 0), reasons, ontology_class, lifecycle


@dataclass
class PDFScore:
    contract_id: str
    contract_name: str
    domain: str
    metadata_path: str       # path to .metadata.json in F-DATA-PDF
    original_pdf_path: str   # mapped path to real PDF in RepositorioGG
    filename: str            # original PDF filename
    relative_path: str
    informational_value: int
    vision_score: int
    combined_score: int
    reasons: List[str] = field(default_factory=list)
    number_of_pages: int = 0
    has_text_content: Optional[bool] = None
    chars_per_page: float = 0.0
    file_size_mb: float = 0.0
    priority_tier: str = "low"
    has_content_md: bool = False
    # Contract scoring fields (3rd dimension)
    contract_value: int = 0
    ontology_class: str = ""
    contract_lifecycle: str = ""
    triple_score: int = 0


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Find and rank high-value PDFs per contract for VLLM analysis."
    )
    p.add_argument(
        "--list-file",
        default="/home/user/ingesta/LISTA_INGESTA_DIRECTORIOS.md",
        help="File with contract directory paths (one per line).",
    )
    p.add_argument(
        "--repo-base",
        default=REPO_PREFIX,
        help="Base path where original PDFs live.",
    )
    p.add_argument(
        "--classification-json", default="",
        help="Optional classify_contracts.py output JSON.",
    )
    p.add_argument("--out-base", default="/home/user/ingesta")
    p.add_argument("--top-n", type=int, default=20)
    p.add_argument("--min-value-score", type=int, default=4)
    p.add_argument("--vision-threshold", type=int, default=5)
    p.add_argument("--min-contract-value", type=int, default=3,
                   help="Minimum contract value score to include as contract candidate.")
    p.add_argument("--enable-contract-scoring", action="store_true",
                   help="Enable contractual value scoring (3rd dimension).")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--max-contracts", type=int, default=0)
    return p.parse_args()


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_contract_id(name: str) -> str:
    up = name.upper()
    m = re.search(r"(\d{2,7})_(\d{4})", up)
    if m:
        return f"{m.group(1)}_{m.group(2)}"
    if up == "CBM":
        return "CBM"
    if up.startswith("MULTICLIENTE"):
        return "MULTICLIENTE"
    slug = re.sub(r"[^A-Z0-9]+", "_", up).strip("_")
    return slug[:40] if slug else "UNKNOWN"


DOMAIN_RULES: List[Tuple[str, List[str]]] = [
    ("seismic_acquisition", ["BGPCOL", "SANDER", "G2SEISMIC", "MULTICLIENTE", "SEISMIC", "SISMIC"]),
    ("onshore_geophysics", ["CARSON", "AEROGRAV", "AEROMAG", "AIRBORNE"]),
    ("terrestrial_geophysics", ["MAGNETOTELUR", "RESISTIV", "POLARIZACION", "GRAVIMET"]),
    ("offshore_bathymetry", ["OFFSHORE", "BATIMETR", "DIMAR", "MULTIHAZ", "MARINO"]),
    ("well_drilling", ["CBM", "POZO", "PERFOR", "WELL", "SCHLUMB"]),
    ("geological_mapping", ["UPTC", "LITHOSPERA", "COGS", "UCALDAS", "UTKPITALGEO", "UNAL", "UTEXPLORASUR"]),
    ("geochemistry", ["GEOQUIM", "ROCK-EVAL", "BIOMARCAD", "KEROG", "TOC"]),
    ("generic", ["SGC", "EAFIT", "ECOPETROL", "FONADE", "UTINTERV", "ASSET_DB"]),
]


def classify_domain(name: str) -> str:
    haystack = name.upper()
    for domain, keywords in DOMAIN_RULES:
        for kw in keywords:
            if kw in haystack:
                return domain
    return "generic"


def load_classification(path: str) -> Dict[str, Dict[str, str]]:
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return {
        c["contract_id"]: {"domain": c.get("domain", "generic"), "tier": str(c.get("tier", 2))}
        for c in data.get("contracts", []) if c.get("contract_id")
    }


def _match_keywords(text: str, keywords: List[str]) -> List[str]:
    text_lower = text.lower()
    return sorted({kw for kw in keywords if kw in text_lower})


def _map_to_original_pdf(metadata_path: Path, contract_base: Path, repo_base: str) -> str:
    """Map a .metadata.json path in F-DATA-PDF to the original PDF in RepositorioGG.

    F-DATA-PDF stores:  .../ORGANIZADO_xxx/INF/file.pdf.metadata.json
    Original PDF lives:  /mnt/RepositorioGG/Contratos VT/ORGANIZADO_xxx/INF/file.pdf
    """
    # The metadata filename is like "file.pdf.metadata.json" -> original is "file.pdf"
    name = metadata_path.name
    if name.endswith(".metadata.json"):
        original_name = name[: -len(".metadata.json")]
    else:
        return ""

    # Build relative path from contract base
    try:
        rel = metadata_path.relative_to(contract_base)
    except ValueError:
        return ""

    # Replace the filename in the relative path
    rel_parent = rel.parent
    original_rel = rel_parent / original_name

    # Map contract base to RepositorioGG
    contract_dir_name = contract_base.name
    return str(Path(repo_base) / contract_dir_name / original_rel)


def score_document_from_pdf(
    pdf_path: Path,
    contract_base: Path,
    contract_id: str,
    contract_name: str,
    domain: str,
) -> Optional[PDFScore]:
    """Score a PDF file directly (no .metadata.json available).

    Used when scanning directories that contain original PDFs without
    the pre-processed derivative files (.metadata.json, .content.md).
    """
    file_name = pdf_path.name
    if not file_name.lower().endswith(".pdf"):
        return None

    reasons: List[str] = []
    info_score = 0
    vision_score = 0

    try:
        rel_path = str(pdf_path.relative_to(contract_base))
    except ValueError:
        rel_path = str(pdf_path)
    rel_lower = rel_path.lower()
    search_text = f"{rel_lower} {file_name.lower()}"

    # 1. High-value keywords in path/filename (+5)
    high_hits = _match_keywords(search_text, HIGH_VALUE_KEYWORDS)
    if high_hits:
        info_score += 5
        reasons.append(f"high_value:{','.join(high_hits[:3])}")

    # 2. Medium-value keywords (+3)
    med_hits = _match_keywords(search_text, MEDIUM_VALUE_KEYWORDS)
    if med_hits and not high_hits:
        info_score += 3
        reasons.append(f"med_value:{','.join(med_hits[:3])}")

    # 3. Directory position bonus
    try:
        path_parts = [p.lower() for p in pdf_path.relative_to(contract_base).parts[:-1]]
    except ValueError:
        path_parts = []
    dir_bonus = 0
    for part in path_parts:
        for dir_key, val in DIR_VALUE.items():
            if dir_key == part or (len(dir_key) > 2 and dir_key in part):
                dir_bonus = max(dir_bonus, val) if val > 0 else min(dir_bonus, val)
    if dir_bonus != 0:
        info_score += dir_bonus
        reasons.append(f"dir:{dir_bonus}")

    # 4. Low-value penalty
    low_hits = _match_keywords(search_text, LOW_VALUE_KEYWORDS)
    if low_hits:
        info_score -= 3
        reasons.append(f"low:{','.join(low_hits[:3])}")

    # 5. File size
    file_size_mb = 0.0
    try:
        file_size_mb = pdf_path.stat().st_size / (1024 * 1024)
    except OSError:
        pass
    if file_size_mb > 10:
        info_score += 1
        reasons.append(f"size:{file_size_mb:.0f}MB")
    # Large PDFs likely have many pages with visual content
    if file_size_mb > 5:
        info_score += 1

    # --- Vision Scoring ---
    vision_score += 1  # is a PDF
    reasons.append("pdf")

    vis_hits = _match_keywords(search_text, VISUAL_KEYWORDS)
    if vis_hits:
        vision_score += 2
        reasons.append(f"visual:{','.join(vis_hits[:4])}")

    # Without metadata we can't check page count or text density,
    # so give a baseline vision score for PDFs in high-value dirs
    if dir_bonus >= 4:
        vision_score += 2
        reasons.append("high_dir_vision")

    # --- Contract value scoring (3rd dimension) ---
    cv_score, cv_reasons, ont_class, lifecycle = _score_contract_value(str(pdf_path), file_name)
    reasons.extend(cv_reasons)

    # --- Combined ---
    combined = info_score + vision_score
    triple = combined + cv_score
    max_score = max(info_score, cv_score)
    if max_score >= 8:
        tier = "critical"
    elif max_score >= 5:
        tier = "high"
    elif max_score >= 3:
        tier = "medium"
    else:
        tier = "low"

    return PDFScore(
        contract_id=contract_id,
        contract_name=contract_name,
        domain=domain,
        metadata_path="",
        original_pdf_path=str(pdf_path),
        filename=file_name,
        relative_path=rel_path,
        informational_value=info_score,
        vision_score=vision_score,
        combined_score=combined,
        reasons=reasons,
        number_of_pages=0,
        has_text_content=None,
        chars_per_page=0.0,
        file_size_mb=file_size_mb,
        priority_tier=tier,
        has_content_md=False,
        contract_value=cv_score,
        ontology_class=ont_class or "",
        contract_lifecycle=lifecycle,
        triple_score=triple,
    )


def score_document(
    meta_path: Path,
    metadata: Dict[str, object],
    contract_base: Path,
    contract_id: str,
    contract_name: str,
    domain: str,
    repo_base: str,
) -> Optional[PDFScore]:
    """Score a document based on its metadata.json file."""
    # Only process files that represent PDFs
    file_type = str(metadata.get("fileType", "")).lower()
    file_name = str(metadata.get("fileName", ""))

    if file_type != "pdf" and not file_name.lower().endswith(".pdf"):
        return None

    reasons: List[str] = []
    info_score = 0
    vision_score = 0

    # Build paths
    original_pdf = _map_to_original_pdf(meta_path, contract_base, repo_base)
    try:
        rel_path = str(meta_path.relative_to(contract_base))
    except ValueError:
        rel_path = str(meta_path)
    rel_lower = rel_path.lower()

    # Check for companion .content.md
    content_md_path = meta_path.parent / (file_name + ".content.md")
    has_content_md = content_md_path.exists()

    # --- Informational Value Scoring ---

    # 1. High-value keywords in path/filename (+5)
    # Also check storageLocation which has the original full path
    storage_loc = str(metadata.get("storageLocation", "")).lower()
    desc = str(metadata.get("description", "") or "")
    search_text = f"{rel_lower} {file_name.lower()} {storage_loc}"

    high_hits = _match_keywords(search_text, HIGH_VALUE_KEYWORDS)
    if high_hits:
        info_score += 5
        reasons.append(f"high_value:{','.join(high_hits[:3])}")

    # 2. Medium-value keywords (+3)
    med_hits = _match_keywords(search_text, MEDIUM_VALUE_KEYWORDS)
    if med_hits and not high_hits:
        info_score += 3
        reasons.append(f"med_value:{','.join(med_hits[:3])}")

    # 3. Directory position bonus
    try:
        path_parts = [p.lower() for p in meta_path.relative_to(contract_base).parts[:-1]]
    except ValueError:
        path_parts = []
    dir_bonus = 0
    for part in path_parts:
        for dir_key, val in DIR_VALUE.items():
            if dir_key == part or (len(dir_key) > 2 and dir_key in part):
                dir_bonus = max(dir_bonus, val) if val > 0 else min(dir_bonus, val)
    if dir_bonus != 0:
        info_score += dir_bonus
        reasons.append(f"dir:{dir_bonus}")

    # 4. Low-value penalty
    low_hits = _match_keywords(search_text, LOW_VALUE_KEYWORDS)
    if low_hits:
        info_score -= 3
        reasons.append(f"low:{','.join(low_hits[:3])}")

    # 5. Page count
    number_of_pages = 0
    try:
        number_of_pages = int(metadata.get("numberOfPages", 0))
    except (ValueError, TypeError):
        pass
    if number_of_pages >= 40:
        info_score += 2
        reasons.append(f"pages:{number_of_pages}")

    # 6. hasTextContent
    has_text_content = None
    raw_htc = metadata.get("hasTextContent")
    if isinstance(raw_htc, bool):
        has_text_content = raw_htc
    elif isinstance(raw_htc, str):
        has_text_content = raw_htc.strip().lower() in ("true", "1", "yes")

    # 7. Description quality
    if len(desc) > 100:
        info_score += 1
        reasons.append("rich_desc")

    # 8. Technical keywords in metadata
    title = str(metadata.get("title", "") or "")
    kw_blob = " ".join(str(k) for k in (metadata.get("keywords") or []))
    meta_blob = f"{title} {desc} {kw_blob}".lower()
    meta_tech = _match_keywords(meta_blob, HIGH_VALUE_KEYWORDS + MEDIUM_VALUE_KEYWORDS)
    if meta_tech:
        info_score += 1
        reasons.append(f"meta:{','.join(meta_tech[:3])}")

    # 9. File size from metadata
    file_size_mb = 0.0
    try:
        file_size_mb = int(metadata.get("fileSizeBytes", 0)) / (1024 * 1024)
    except (ValueError, TypeError):
        pass
    if file_size_mb > 10:
        info_score += 1
        reasons.append(f"size:{file_size_mb:.0f}MB")

    # 10. Content text density
    chars_per_page = 0.0
    if has_content_md and number_of_pages > 0:
        try:
            content_len = content_md_path.stat().st_size
            chars_per_page = content_len / max(number_of_pages, 1)
        except OSError:
            pass

    # --- Vision Scoring ---
    vision_score += 1  # is a PDF
    reasons.append("pdf")

    vis_hits = _match_keywords(search_text, VISUAL_KEYWORDS)
    if vis_hits:
        vision_score += 2
        reasons.append(f"visual:{','.join(vis_hits[:4])}")

    if number_of_pages >= 40:
        vision_score += 2

    if has_text_content is False:
        vision_score += 3
        reasons.append("scanned")

    if 0 < chars_per_page < 1200 and number_of_pages > 0:
        vision_score += 2
        reasons.append(f"low_dens:{chars_per_page:.0f}")

    # --- Contract value scoring (3rd dimension) ---
    cv_score, cv_reasons, ont_class, lifecycle = _score_contract_value(
        str(meta_path), file_name
    )
    reasons.extend(cv_reasons)

    # --- Combined ---
    combined = info_score + vision_score
    triple = combined + cv_score
    max_score = max(info_score, cv_score)
    if max_score >= 8:
        tier = "critical"
    elif max_score >= 5:
        tier = "high"
    elif max_score >= 3:
        tier = "medium"
    else:
        tier = "low"

    return PDFScore(
        contract_id=contract_id,
        contract_name=contract_name,
        domain=domain,
        metadata_path=str(meta_path),
        original_pdf_path=original_pdf,
        filename=file_name,
        relative_path=rel_path,
        informational_value=info_score,
        vision_score=vision_score,
        combined_score=combined,
        reasons=reasons,
        number_of_pages=number_of_pages,
        has_text_content=has_text_content,
        chars_per_page=chars_per_page,
        file_size_mb=file_size_mb,
        priority_tier=tier,
        has_content_md=has_content_md,
        contract_value=cv_score,
        ontology_class=ont_class or "",
        contract_lifecycle=lifecycle,
        triple_score=triple,
    )


def scan_contract(
    contract_path: Path,
    contract_id: str,
    contract_name: str,
    domain: str,
    vision_threshold: int,
    repo_base: str,
) -> List[PDFScore]:
    """Scan a contract directory for *.metadata.json and score each PDF.

    Falls back to direct *.pdf scanning when no .metadata.json files are found
    (e.g. when pointing to /mnt/RepositorioGG/Contratos VT/ which contains
    only original PDFs without pre-processed derivatives).
    """
    results: List[PDFScore] = []
    if not contract_path.exists():
        return results

    # Try metadata-based scanning first
    meta_count = 0
    for meta_path in contract_path.rglob("*.metadata.json"):
        if not meta_path.is_file():
            continue
        meta_count += 1
        try:
            metadata = json.loads(meta_path.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue

        result = score_document(
            meta_path=meta_path,
            metadata=metadata,
            contract_base=contract_path,
            contract_id=contract_id,
            contract_name=contract_name,
            domain=domain,
            repo_base=repo_base,
        )
        if result is not None:
            results.append(result)

    # Fallback: direct PDF scanning when no metadata files exist
    if meta_count == 0:
        for pdf_path in contract_path.rglob("*.[pP][dD][fF]"):
            if not pdf_path.is_file():
                continue
            result = score_document_from_pdf(
                pdf_path=pdf_path,
                contract_base=contract_path,
                contract_id=contract_id,
                contract_name=contract_name,
                domain=domain,
            )
            if result is not None:
                results.append(result)

    return sorted(results, key=lambda r: r.combined_score, reverse=True)


def write_csv_report(path: Path, scores: List[PDFScore]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "contract_id", "contract_name", "domain", "priority_tier",
        "informational_value", "vision_score", "contract_value",
        "combined_score", "triple_score",
        "ontology_class", "contract_lifecycle",
        "filename", "relative_path", "original_pdf_path", "metadata_path",
        "number_of_pages", "has_text_content", "has_content_md",
        "chars_per_page", "file_size_mb", "reasons",
    ]
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for s in scores:
            w.writerow({
                "contract_id": s.contract_id,
                "contract_name": s.contract_name,
                "domain": s.domain,
                "priority_tier": s.priority_tier,
                "informational_value": s.informational_value,
                "vision_score": s.vision_score,
                "contract_value": s.contract_value,
                "combined_score": s.combined_score,
                "triple_score": s.triple_score,
                "ontology_class": s.ontology_class,
                "contract_lifecycle": s.contract_lifecycle,
                "filename": s.filename,
                "relative_path": s.relative_path,
                "original_pdf_path": s.original_pdf_path,
                "metadata_path": s.metadata_path,
                "number_of_pages": s.number_of_pages,
                "has_text_content": "" if s.has_text_content is None else str(s.has_text_content).lower(),
                "has_content_md": str(s.has_content_md).lower(),
                "chars_per_page": f"{s.chars_per_page:.1f}" if s.chars_per_page else "",
                "file_size_mb": f"{s.file_size_mb:.2f}",
                "reasons": " | ".join(s.reasons),
            })


def main() -> None:
    args = parse_args()
    list_file = Path(args.list_file)
    if not list_file.exists():
        print(f"ERROR: List file not found: {list_file}", file=sys.stderr)
        sys.exit(1)

    out_base = Path(args.out_base)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    paths: List[str] = []
    for line in list_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            paths.append(line)

    if args.max_contracts > 0:
        paths = paths[:args.max_contracts]

    classification = load_classification(args.classification_json)

    all_scores: List[PDFScore] = []
    contract_summaries: List[Dict[str, object]] = []

    for path_text in paths:
        contract_path = Path(path_text)
        contract_name = contract_path.name
        contract_id = parse_contract_id(contract_name)
        cls_info = classification.get(contract_id, {})
        domain = cls_info.get("domain") or classify_domain(contract_name)

        print(f"[SCAN] {contract_id} ({domain}) -> {contract_path}")

        scores = scan_contract(
            contract_path=contract_path,
            contract_id=contract_id,
            contract_name=contract_name,
            domain=domain,
            vision_threshold=args.vision_threshold,
            repo_base=args.repo_base,
        )
        all_scores.extend(scores)

        critical = sum(1 for s in scores if s.priority_tier == "critical")
        high = sum(1 for s in scores if s.priority_tier == "high")
        medium = sum(1 for s in scores if s.priority_tier == "medium")
        vision_req = sum(1 for s in scores if s.vision_score >= args.vision_threshold)

        contract_summaries.append({
            "contract_id": contract_id,
            "contract_name": contract_name,
            "domain": domain,
            "total_pdfs": len(scores),
            "critical": critical,
            "high": high,
            "medium": medium,
            "vision_required": vision_req,
            "top_docs": [
                {
                    "filename": s.filename,
                    "info_value": s.informational_value,
                    "vision_score": s.vision_score,
                    "combined": s.combined_score,
                    "tier": s.priority_tier,
                }
                for s in scores[:args.top_n]
            ],
        })
        print(f"  Docs: {len(scores)} | Critical: {critical} | High: {high} | Vision: {vision_req}")

    if args.dry_run:
        print(f"\n[DRY-RUN] Total docs scanned: {len(all_scores)}")
        print(f"[DRY-RUN] Critical: {sum(1 for s in all_scores if s.priority_tier == 'critical')}")
        print(f"[DRY-RUN] High: {sum(1 for s in all_scores if s.priority_tier == 'high')}")
        return

    # 1. Full ranking CSV
    full_csv = out_base / f"logs/key_pdfs_by_contract_{ts}.csv"
    write_csv_report(full_csv, all_scores)
    print(f"\nFull ranking: {full_csv}")

    # 2. Vision candidates prioritized (geocientific path)
    vision_candidates = [
        s for s in all_scores
        if s.vision_score >= args.vision_threshold and s.informational_value >= args.min_value_score
    ]
    vision_candidates.sort(key=lambda s: s.combined_score, reverse=True)
    vision_csv = out_base / f"logs/vision_candidates_prioritized_{ts}.csv"
    write_csv_report(vision_csv, vision_candidates)
    print(f"Vision candidates: {vision_csv} ({len(vision_candidates)} docs)")

    # 2b. Contract candidates prioritized (contractual path)
    if args.enable_contract_scoring:
        vision_paths_set = {s.original_pdf_path for s in vision_candidates}
        contract_candidates = [
            s for s in all_scores
            if s.contract_value >= args.min_contract_value
            and s.ontology_class
            and s.original_pdf_path not in vision_paths_set  # avoid duplicates
        ]
        contract_candidates.sort(key=lambda s: s.triple_score, reverse=True)
        contract_csv = out_base / f"logs/contract_candidates_prioritized_{ts}.csv"
        write_csv_report(contract_csv, contract_candidates)
        print(f"Contract candidates: {contract_csv} ({len(contract_candidates)} docs)")

        # Contract candidate paths for pipeline
        contract_paths_list = out_base / f"logs/contract_candidates_paths_{ts}.txt"
        contract_paths_list.write_text(
            "\n".join(s.original_pdf_path for s in contract_candidates if s.original_pdf_path) + "\n",
            encoding="utf-8",
        )
        print(f"Contract paths list: {contract_paths_list}")

    # 3. RAG training priority JSON
    rag_priority = {
        "generated_at": now_utc_iso(),
        "list_file": str(list_file),
        "config": {
            "top_n": args.top_n,
            "min_value_score": args.min_value_score,
            "vision_threshold": args.vision_threshold,
            "repo_base": args.repo_base,
        },
        "summary": {
            "total_contracts": len(contract_summaries),
            "total_pdfs_scanned": len(all_scores),
            "critical_pdfs": sum(1 for s in all_scores if s.priority_tier == "critical"),
            "high_pdfs": sum(1 for s in all_scores if s.priority_tier == "high"),
            "vision_candidates": len(vision_candidates),
            "contract_candidates": len(contract_candidates) if args.enable_contract_scoring else 0,
        },
        "contracts": contract_summaries,
        "global_top_documents": [
            {
                "contract_id": s.contract_id,
                "domain": s.domain,
                "filename": s.filename,
                "original_pdf_path": s.original_pdf_path,
                "metadata_path": s.metadata_path,
                "informational_value": s.informational_value,
                "vision_score": s.vision_score,
                "combined_score": s.combined_score,
                "priority_tier": s.priority_tier,
                "number_of_pages": s.number_of_pages,
                "reasons": s.reasons,
            }
            for s in sorted(all_scores, key=lambda x: x.combined_score, reverse=True)[:50]
        ],
    }
    rag_json = out_base / f"logs/rag_training_priority_{ts}.json"
    rag_json.parent.mkdir(parents=True, exist_ok=True)
    rag_json.write_text(json.dumps(rag_priority, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"RAG priority: {rag_json}")

    # 4. Vision candidate paths (original PDFs for VLLM pipeline)
    vision_list = out_base / f"logs/vision_candidates_paths_{ts}.txt"
    vision_list.write_text(
        "\n".join(s.original_pdf_path for s in vision_candidates if s.original_pdf_path) + "\n",
        encoding="utf-8",
    )
    print(f"Vision paths list: {vision_list}")

    print(f"\nTotal docs scanned: {len(all_scores)}")
    print(f"Critical: {sum(1 for s in all_scores if s.priority_tier == 'critical')}")
    print(f"High: {sum(1 for s in all_scores if s.priority_tier == 'high')}")
    print(f"Vision candidates (value+vision): {len(vision_candidates)}")
    if args.enable_contract_scoring:
        print(f"Contract candidates (contract_value>={args.min_contract_value}): {len(contract_candidates)}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        raise
