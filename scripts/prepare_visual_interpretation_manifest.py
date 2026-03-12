#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


@dataclass
class VisualRecord:
    source_path: str
    page: int
    figure_id: str
    summary: str
    extracted_facts: List[str]
    numeric_values: List[Dict[str, object]]
    geoscience_entities: List[str]
    confidence: float
    provider: str
    generated_at: str
    contract: str
    contract_id: str
    domain: str


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Build staging + manifest for docs_visual_interpretation from OPUS/GPT JSON outputs."
    )
    p.add_argument(
        "--analysis-dir",
        required=True,
        help="Directory with JSON outputs from OPUS/GPT (supports nested).",
    )
    p.add_argument(
        "--analysis-pattern",
        default="*.json",
        help="Glob pattern for analysis files within analysis-dir.",
    )
    p.add_argument(
        "--docs-content-manifest",
        default="",
        help="Optional docs_content manifest for metadata fallback (contract/domain mapping).",
    )
    p.add_argument(
        "--out-base",
        default="/home/user/ingesta",
        help="Output base directory (staging/manifests).",
    )
    p.add_argument(
        "--provider-default",
        default="external_vlm",
        help="Default provider label when missing in JSON (e.g., opus-4.6, gpt-5.2).",
    )
    p.add_argument(
        "--contract-default",
        default="",
        help="Default contract name when missing.",
    )
    p.add_argument(
        "--contract-id-default",
        default="",
        help="Default contract_id when missing.",
    )
    p.add_argument(
        "--domain-default",
        default="generic",
        help="Default domain when missing.",
    )
    p.add_argument(
        "--variant",
        default="compact",
        help="Variant value to store in manifest rows.",
    )
    p.add_argument(
        "--per-contract-layout",
        action="store_true",
        help="Write staging/manifests grouped by contract_id.",
    )
    p.add_argument(
        "--output-manifest",
        default="",
        help="Optional output manifest path (only for non per-contract mode).",
    )
    p.add_argument(
        "--contract-mode",
        action="store_true",
        help="Process contractual document JSONs and write to docs_contractual collection.",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Do not write files, print summary only.",
    )
    return p.parse_args()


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


def source_doc_from_content_md(path_text: str) -> str:
    if path_text.endswith(".content.md"):
        return path_text[: -len(".content.md")]
    return path_text


def load_docs_content_lookup(path: Path) -> Dict[str, Dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"docs-content manifest not found: {path}")
    lookup: Dict[str, Dict[str, str]] = {}
    with path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            source_doc = source_doc_from_content_md(row.get("source_path", ""))
            if not source_doc:
                continue
            lookup[source_doc] = {
                "contract": row.get("contract", ""),
                "contract_id": row.get("contract_id", ""),
                "domain": row.get("domain", ""),
            }
    return lookup


def _to_list(value: object) -> List[object]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _to_float(value: object) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def _to_int(value: object) -> int:
    try:
        return int(float(value))
    except Exception:
        return 0


def _normalize_numeric_values(value: object) -> List[Dict[str, object]]:
    out: List[Dict[str, object]] = []
    for item in _to_list(value):
        if isinstance(item, dict):
            out.append(item)
        else:
            out.append({"value": item})
    return out


def _normalize_page_record(shared: Dict[str, object], page_item: Dict[str, object]) -> Dict[str, object]:
    out = dict(shared)
    out.update(page_item)
    return out


def iter_raw_records(payload: object) -> Iterable[Dict[str, object]]:
    if isinstance(payload, list):
        for item in payload:
            if isinstance(item, dict):
                yield item
        return

    if not isinstance(payload, dict):
        return

    if isinstance(payload.get("records"), list):
        for item in payload["records"]:
            if isinstance(item, dict):
                yield item
        return

    pages = payload.get("pages")
    if isinstance(pages, list):
        shared = {
            "source_path": payload.get("source_path") or payload.get("source_doc") or payload.get("source_doc_path"),
            "provider": payload.get("provider") or payload.get("analysis_provider"),
            "generated_at": payload.get("generated_at") or payload.get("analysis_generated_at"),
            "contract": payload.get("contract") or payload.get("contract_name"),
            "contract_id": payload.get("contract_id"),
            "domain": payload.get("domain"),
        }
        for page_item in pages:
            if isinstance(page_item, dict):
                yield _normalize_page_record(shared, page_item)
        return

    yield payload


def normalize_visual_record(
    raw: Dict[str, object],
    *,
    provider_default: str,
    contract_default: str,
    contract_id_default: str,
    domain_default: str,
    docs_lookup: Dict[str, Dict[str, str]],
) -> VisualRecord | None:
    source_path = (
        str(raw.get("source_path") or raw.get("source_doc") or raw.get("source_doc_path") or "").strip()
    )
    if not source_path:
        return None

    page = _to_int(raw.get("page", 0))
    figure_id = str(raw.get("figure_id") or raw.get("figure") or "").strip()
    summary = str(raw.get("summary") or raw.get("analysis") or raw.get("description") or "").strip()
    extracted_facts = [str(x).strip() for x in _to_list(raw.get("extracted_facts")) if str(x).strip()]
    numeric_values = _normalize_numeric_values(raw.get("numeric_values"))
    geoscience_entities = [
        str(x).strip() for x in _to_list(raw.get("geoscience_entities")) if str(x).strip()
    ]
    confidence = _to_float(raw.get("confidence", 0.0))
    provider = str(raw.get("provider") or raw.get("analysis_provider") or provider_default).strip()
    generated_at = str(raw.get("generated_at") or raw.get("analysis_generated_at") or "").strip()

    lookup = docs_lookup.get(source_path, {})

    contract = str(raw.get("contract") or raw.get("contract_name") or lookup.get("contract") or contract_default).strip()
    contract_id = str(raw.get("contract_id") or lookup.get("contract_id") or contract_id_default).strip()
    domain = str(raw.get("domain") or lookup.get("domain") or domain_default).strip()

    if not contract_id:
        contract_id = parse_contract_id(contract) if contract else "UNKNOWN"

    if not summary and not extracted_facts and not geoscience_entities and not numeric_values:
        return None

    return VisualRecord(
        source_path=source_path,
        page=page,
        figure_id=figure_id,
        summary=summary,
        extracted_facts=extracted_facts,
        numeric_values=numeric_values,
        geoscience_entities=geoscience_entities,
        confidence=confidence,
        provider=provider,
        generated_at=generated_at,
        contract=contract,
        contract_id=contract_id,
        domain=domain,
    )


def build_staged_filename(record: VisualRecord) -> str:
    source_name = Path(record.source_path).name
    base = source_name
    if base.lower().endswith(".pdf"):
        base = base[: -4]
    page_tag = f"p{record.page}" if record.page > 0 else "p0"
    provider_tag = re.sub(r"[^A-Za-z0-9]+", "_", record.provider).strip("_") or "provider"
    fig_tag = re.sub(r"[^A-Za-z0-9]+", "_", record.figure_id).strip("_")[:30] if record.figure_id else ""
    if fig_tag:
        return f"{base}.{page_tag}.{provider_tag}.{fig_tag}.visual.txt"
    return f"{base}.{page_tag}.{provider_tag}.visual.txt"


def build_header(record: VisualRecord, source_rel_path: str) -> str:
    header = [
        "---",
        "doc_type: docs_visual_interpretation",
        "collection: docs_visual_interpretation",
        f"contract: {json.dumps(record.contract, ensure_ascii=False)}",
        f"contract_id: {json.dumps(record.contract_id, ensure_ascii=False)}",
        f"domain: {json.dumps(record.domain, ensure_ascii=False)}",
        f"source_path: {json.dumps(record.source_path, ensure_ascii=False)}",
        f"source_rel_path: {json.dumps(source_rel_path, ensure_ascii=False)}",
        f"visual_page: {record.page}",
        f"figure_id: {json.dumps(record.figure_id, ensure_ascii=False)}",
        f"analysis_provider: {json.dumps(record.provider, ensure_ascii=False)}",
        f"analysis_generated_at: {json.dumps(record.generated_at, ensure_ascii=False)}",
        f"confidence: {record.confidence:.4f}",
        "analysis_status: completed",
        "---",
        "",
    ]
    return "\n".join(header)


def build_body(record: VisualRecord) -> str:
    lines: List[str] = [
        "# Visual Interpretation",
        "",
        "## Summary",
        record.summary if record.summary else "(sin resumen)",
        "",
        "## Extracted Facts",
    ]
    if record.extracted_facts:
        lines.extend([f"- {x}" for x in record.extracted_facts])
    else:
        lines.append("- (sin hechos extraidos)")

    lines.extend(["", "## Numeric Values"])
    if record.numeric_values:
        for item in record.numeric_values:
            lines.append(f"- {json.dumps(item, ensure_ascii=False)}")
    else:
        lines.append("- (sin valores numericos)")

    lines.extend(["", "## Geoscience Entities"])
    if record.geoscience_entities:
        lines.extend([f"- {x}" for x in record.geoscience_entities])
    else:
        lines.append("- (sin entidades)")

    lines.append("")
    return "\n".join(lines)


def build_contract_body(raw: Dict[str, object]) -> str:
    """Build text body from contractual VLLM JSON output."""
    lines: List[str] = [
        "# Documento Contractual",
        "",
    ]
    doc_type = str(raw.get("document_type", "desconocido"))
    lines.append(f"**Tipo:** {doc_type}")
    lines.append("")

    # Parties
    parties = raw.get("parties")
    if parties and isinstance(parties, list):
        lines.append("## Partes")
        for p in parties:
            if isinstance(p, dict):
                lines.append(f"- {p.get('role', '?')}: {p.get('name', '?')}")
        lines.append("")

    # Contract object
    obj = raw.get("contract_object")
    if obj:
        lines.append("## Objeto Contractual")
        lines.append(str(obj))
        lines.append("")

    # Obligations
    obligations = raw.get("obligations")
    if obligations and isinstance(obligations, list):
        lines.append("## Obligaciones")
        for ob in obligations:
            lines.append(f"- {ob}")
        lines.append("")

    # Area
    area = raw.get("area")
    if area and isinstance(area, dict):
        lines.append("## Area Contractual")
        for k, v in area.items():
            if v:
                lines.append(f"- {k}: {v}")
        lines.append("")

    # Dates
    dates = raw.get("dates")
    if dates and isinstance(dates, dict):
        lines.append("## Fechas")
        for k, v in dates.items():
            if v:
                lines.append(f"- {k}: {v}")
        lines.append("")

    # Modifications
    mods = raw.get("modifications")
    if mods and isinstance(mods, list):
        lines.append("## Modificaciones")
        for m in mods:
            if isinstance(m, dict):
                lines.append(f"- {m.get('type', '?')}: {m.get('description', '?')}")
        lines.append("")

    # Values
    values = raw.get("values")
    if values and isinstance(values, list):
        lines.append("## Valores")
        for v in values:
            if isinstance(v, dict):
                lines.append(f"- {v.get('concept', '?')}: {v.get('amount', '?')} {v.get('currency', '')}")
        lines.append("")

    # Status
    status = raw.get("status")
    if status:
        lines.append(f"**Estado:** {status}")
        lines.append("")

    # Extracted facts
    facts = raw.get("extracted_facts")
    if facts and isinstance(facts, list):
        lines.append("## Hechos Extraidos")
        for f in facts:
            lines.append(f"- {f}")
        lines.append("")

    return "\n".join(lines)


def make_doc_id(record: VisualRecord, staged_path: Path) -> str:
    raw = f"{record.source_path}|{record.page}|{record.provider}|{staged_path.name}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def write_manifest(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "doc_id",
                "source_path",
                "staged_path",
                "collection",
                "doc_type",
                "variant",
                "contract",
                "contract_id",
                "domain",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()

    analysis_dir = Path(args.analysis_dir)
    if not analysis_dir.exists():
        raise FileNotFoundError(f"analysis-dir not found: {analysis_dir}")

    docs_lookup: Dict[str, Dict[str, str]] = {}
    if args.docs_content_manifest:
        docs_lookup = load_docs_content_lookup(Path(args.docs_content_manifest))

    analysis_files = sorted(analysis_dir.rglob(args.analysis_pattern))
    if not analysis_files:
        print("No analysis files found.")
        return

    normalized: List[VisualRecord] = []
    skipped = 0
    for fpath in analysis_files:
        try:
            payload = json.loads(fpath.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            skipped += 1
            continue

        for raw in iter_raw_records(payload):
            rec = normalize_visual_record(
                raw,
                provider_default=args.provider_default,
                contract_default=args.contract_default,
                contract_id_default=args.contract_id_default,
                domain_default=args.domain_default,
                docs_lookup=docs_lookup,
            )
            if rec is None:
                skipped += 1
                continue
            normalized.append(rec)

    if not normalized:
        print("No valid visual interpretation records found.")
        return

    # Determine collection name based on mode
    collection_name = "docs_contractual" if args.contract_mode else "docs_visual_interpretation"
    staging_subdir = "docs_contractual" if args.contract_mode else "docs_visual_interpretation"

    out_base = Path(args.out_base)
    global_rows: List[Dict[str, str]] = []
    per_contract_rows: Dict[str, List[Dict[str, str]]] = {}

    for rec in normalized:
        rel_from_fdata = rec.source_path
        marker = "/mnt/FDATA/F-DATA-PDF/"
        if marker in rec.source_path:
            rel_from_fdata = rec.source_path.split(marker, 1)[1]

        if args.per_contract_layout:
            staging_dir = out_base / "staging" / rec.contract_id / staging_subdir
        else:
            staging_dir = out_base / "staging" / staging_subdir

        staged_name = build_staged_filename(rec)
        staged_path = staging_dir / staged_name

        content = build_header(rec, rel_from_fdata) + build_body(rec)
        if not args.dry_run:
            staged_path.parent.mkdir(parents=True, exist_ok=True)
            staged_path.write_text(content, encoding="utf-8")

        row = {
            "doc_id": make_doc_id(rec, staged_path),
            "source_path": rec.source_path,
            "staged_path": str(staged_path),
            "collection": collection_name,
            "doc_type": collection_name,
            "variant": args.variant,
            "contract": rec.contract,
            "contract_id": rec.contract_id,
            "domain": rec.domain,
        }
        global_rows.append(row)
        per_contract_rows.setdefault(rec.contract_id, []).append(row)

    summary = {
        "analysis_files": len(analysis_files),
        "valid_records": len(normalized),
        "manifest_rows": len(global_rows),
        "skipped_records": skipped,
        "contracts": sorted(per_contract_rows.keys()),
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))

    if args.dry_run:
        return

    manifest_filename = f"{collection_name}_manifest.csv"

    if args.per_contract_layout:
        for contract_id, rows in per_contract_rows.items():
            manifest_path = out_base / "manifests" / contract_id / manifest_filename
            write_manifest(manifest_path, rows)
            print(f"Manifest written: {manifest_path} ({len(rows)} rows)")
    else:
        if args.output_manifest:
            manifest_path = Path(args.output_manifest)
        else:
            manifest_path = out_base / "manifests" / manifest_filename
        write_manifest(manifest_path, global_rows)
        print(f"Manifest written: {manifest_path} ({len(global_rows)} rows)")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        raise
