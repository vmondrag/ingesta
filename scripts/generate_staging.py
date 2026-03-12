#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Tuple


DOMAIN_CHOICES = [
    "seismic_acquisition",
    "onshore_geophysics",
    "terrestrial_geophysics",
    "offshore_bathymetry",
    "well_drilling",
    "geological_mapping",
    "geochemistry",
    "generic",
]


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Generate staging text files and manifests for GIS metadata, well log metadata, and docs content."
    )
    p.add_argument(
        "--base",
        default="/mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON",
        help="Base directory to scan.",
    )
    p.add_argument(
        "--contracts-file",
        default="",
        help="Optional file with one contract per line: base_path[,contract_id[,domain]].",
    )
    p.add_argument(
        "--contract-id",
        default="",
        help="Contract identifier, e.g. 035_2008. If provided, output is grouped by contract.",
    )
    p.add_argument(
        "--domain",
        default="",
        help=f"Domain for metadata header. Choices: {', '.join(DOMAIN_CHOICES)}",
    )
    p.add_argument(
        "--per-contract",
        action="store_true",
        help="Force output layout staging/{contract_id}/... and manifests/{contract_id}/...",
    )
    p.add_argument(
        "--out-base",
        default="/home/user/ingesta",
        help="Output base directory (will use staging/ and manifests/).",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan and report counts without writing files.",
    )
    p.add_argument(
        "--include-json",
        action="store_true",
        help="Keep full JSON blocks in staged text (full mode).",
    )
    p.add_argument(
        "--emit-both",
        action="store_true",
        help="Generate both compact and full variants: *_compact.txt and *_full.txt.",
    )
    return p.parse_args()


def md5_bytes(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def safe_quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def infer_contract_id(contract_name: str) -> str:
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


def normalize_domain(domain: str) -> str:
    if not domain:
        return "generic"
    if domain not in DOMAIN_CHOICES:
        raise ValueError(f"Invalid --domain '{domain}'. Must be one of: {', '.join(DOMAIN_CHOICES)}")
    return domain


def strip_json_blocks(text: str) -> str:
    lines = text.splitlines()
    out: List[str] = []
    in_json_block = False
    for line in lines:
        if line.strip().lower().startswith("```json"):
            in_json_block = True
            continue
        if in_json_block and line.strip().startswith("```"):
            in_json_block = False
            continue
        if in_json_block:
            continue
        out.append(line)
    return "\n".join(out).strip() + "\n"


def strip_from_heading(text: str, heading: str) -> str:
    idx = text.find(heading)
    if idx == -1:
        return text
    return text[:idx].rstrip() + "\n"


def build_output_path(out_dir: Path, src_path: Path, base: Path, variant: str, emit_both: bool) -> Path:
    rel = src_path.relative_to(base)
    stemmed = out_dir / rel.with_suffix("")
    if emit_both:
        return Path(f"{stemmed}_{variant}.txt")
    return Path(f"{stemmed}.txt")


def build_header(
    doc_type: str,
    source_path: Path,
    base: Path,
    collection: str,
    contract_name: str,
    contract_id: str,
    domain: str,
) -> str:
    try:
        rel = str(source_path.relative_to(base))
    except Exception:
        rel = str(source_path)

    header = [
        "---",
        f"doc_type: {doc_type}",
        f"collection: {collection}",
        f"contract: {safe_quote(contract_name)}",
        f"contract_id: {safe_quote(contract_id)}",
        f"domain: {safe_quote(domain)}",
        f"source_path: {safe_quote(str(source_path))}",
        f"source_rel_path: {safe_quote(rel)}",
        "---",
        "",
    ]
    return "\n".join(header)


def is_gis_md(path: Path) -> bool:
    if path.suffix.lower() != ".md":
        return False
    name = path.name.lower()
    if name.endswith(".content.md"):
        return False
    if name.endswith("_metadata.md"):
        return False
    parts = [p.lower() for p in path.parts]
    return "gis" in parts


def is_well_log_md(path: Path, text: str) -> bool:
    if path.suffix.lower() != ".md":
        return False
    if not path.name.lower().endswith("_metadata.md"):
        return False
    # Heuristic: LAS metadata marker
    if "formato detectado" in text.lower() and "las" in text.lower():
        return True
    if "format" in text.lower() and "las" in text.lower():
        return True
    return False


def is_docs_content_md(path: Path) -> bool:
    return path.suffix.lower() == ".md" and path.name.lower().endswith(".content.md")


def iter_files(base: Path) -> Iterable[Path]:
    return (p for p in base.rglob("*") if p.is_file())


def write_text(path: Path, content: str, dry_run: bool) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def prepare_gis(
    files: Iterable[Path],
    base: Path,
    out_dir: Path,
    contract_name: str,
    contract_id: str,
    domain: str,
    variant: str,
    include_json: bool,
    emit_both: bool,
    dry_run: bool,
) -> List[Tuple[str, Path, Path, str]]:
    records: List[Tuple[str, Path, Path, str]] = []
    for p in files:
        if not is_gis_md(p):
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        if include_json:
            text = raw
        else:
            text = strip_json_blocks(raw)
            text = strip_from_heading(text, "## Esquema JSON")
        header = build_header(
            doc_type="gis_metadata",
            source_path=p,
            base=base,
            collection="gis_metadata",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
        )
        content = header + text
        out_path = build_output_path(out_dir, p, base, variant, emit_both)
        write_text(out_path, content, dry_run)
        records.append((md5_bytes(content.encode("utf-8")), p, out_path, variant))
    return records


def prepare_well_logs(
    files: Iterable[Path],
    base: Path,
    out_dir: Path,
    contract_name: str,
    contract_id: str,
    domain: str,
    variant: str,
    include_json: bool,
    emit_both: bool,
    dry_run: bool,
) -> List[Tuple[str, Path, Path, str]]:
    records: List[Tuple[str, Path, Path, str]] = []
    for p in files:
        if p.suffix.lower() != ".md" or not p.name.lower().endswith("_metadata.md"):
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        if not is_well_log_md(p, raw):
            continue
        if include_json:
            text = raw
        else:
            text = strip_from_heading(raw, "## JSON en Bruto")
            text = strip_json_blocks(text)
        header = build_header(
            doc_type="well_log_metadata",
            source_path=p,
            base=base,
            collection="well_logs",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
        )
        content = header + text
        out_path = build_output_path(out_dir, p, base, variant, emit_both)
        write_text(out_path, content, dry_run)
        records.append((md5_bytes(content.encode("utf-8")), p, out_path, variant))
    return records


def prepare_docs_content(
    files: Iterable[Path],
    base: Path,
    out_dir: Path,
    contract_name: str,
    contract_id: str,
    domain: str,
    variant: str,
    emit_both: bool,
    dry_run: bool,
) -> List[Tuple[str, Path, Path, str]]:
    records: List[Tuple[str, Path, Path, str]] = []
    for p in files:
        if not is_docs_content_md(p):
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        header = build_header(
            doc_type="docs_content",
            source_path=p,
            base=base,
            collection="docs_content",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
        )
        content = header + raw
        out_path = build_output_path(out_dir, p, base, variant, emit_both)
        write_text(out_path, content, dry_run)
        records.append((md5_bytes(content.encode("utf-8")), p, out_path, variant))
    return records


def write_manifest(
    path: Path,
    records: List[Tuple[str, Path, Path, str]],
    collection: str,
    doc_type: str,
    contract_name: str,
    contract_id: str,
    domain: str,
    dry_run: bool,
) -> None:
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "doc_id",
                "source_path",
                "staged_path",
                "collection",
                "doc_type",
                "variant",
                "contract",
                "contract_id",
                "domain",
            ]
        )
        for doc_id, src, dst, variant in records:
            w.writerow([doc_id, str(src), str(dst), collection, doc_type, variant, contract_name, contract_id, domain])


def parse_contracts_file(path: Path, default_domain: str) -> List[Dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"contracts file not found: {path}")

    out: List[Dict[str, str]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split(",")]
        base_text = parts[0]
        base = Path(base_text)
        contract_name = base.name
        contract_id = parts[1] if len(parts) >= 2 and parts[1] else infer_contract_id(contract_name)
        domain = parts[2] if len(parts) >= 3 and parts[2] else default_domain
        out.append(
            {
                "base": str(base),
                "contract_name": contract_name,
                "contract_id": contract_id,
                "domain": normalize_domain(domain),
            }
        )
    return out


def process_contract(
    *,
    base: Path,
    out_base: Path,
    contract_name: str,
    contract_id: str,
    domain: str,
    per_contract_layout: bool,
    include_json: bool,
    emit_both: bool,
    dry_run: bool,
) -> Dict[str, int]:
    if not base.exists():
        print(f"[WARN] Base directory does not exist: {base}")
        return {"gis": 0, "well_logs": 0, "docs_content": 0}

    files = list(iter_files(base))

    if per_contract_layout:
        staging_base = out_base / "staging" / contract_id
        manifests_base = out_base / "manifests" / contract_id
    else:
        staging_base = out_base / "staging"
        manifests_base = out_base / "manifests"

    gis_out = staging_base / "gis_metadata"
    well_out = staging_base / "well_logs"
    docs_out = staging_base / "docs_content"

    variants = ["compact", "full"] if emit_both else (["full"] if include_json else ["compact"])

    gis_total = 0
    well_total = 0
    docs_total = 0
    for variant in variants:
        keep_json = variant == "full"
        gis_records = prepare_gis(
            files,
            base,
            gis_out,
            contract_name,
            contract_id,
            domain,
            variant,
            keep_json,
            emit_both,
            dry_run,
        )
        well_records = prepare_well_logs(
            files,
            base,
            well_out,
            contract_name,
            contract_id,
            domain,
            variant,
            keep_json,
            emit_both,
            dry_run,
        )
        docs_records = prepare_docs_content(
            files,
            base,
            docs_out,
            contract_name,
            contract_id,
            domain,
            variant,
            emit_both,
            dry_run,
        )

        gis_total += len(gis_records)
        well_total += len(well_records)
        docs_total += len(docs_records)

        if emit_both:
            gis_manifest = manifests_base / f"gis_metadata_manifest_{variant}.csv"
            well_manifest = manifests_base / f"well_logs_manifest_{variant}.csv"
            docs_manifest = manifests_base / f"docs_content_manifest_{variant}.csv"
        else:
            gis_manifest = manifests_base / "gis_metadata_manifest.csv"
            well_manifest = manifests_base / "well_logs_manifest.csv"
            docs_manifest = manifests_base / "docs_content_manifest.csv"

        write_manifest(
            gis_manifest,
            gis_records,
            collection="gis_metadata",
            doc_type="gis_metadata",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
            dry_run=dry_run,
        )
        write_manifest(
            well_manifest,
            well_records,
            collection="well_logs",
            doc_type="well_log_metadata",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
            dry_run=dry_run,
        )
        write_manifest(
            docs_manifest,
            docs_records,
            collection="docs_content",
            doc_type="docs_content",
            contract_name=contract_name,
            contract_id=contract_id,
            domain=domain,
            dry_run=dry_run,
        )
        print(f"[{contract_id}] GIS records ({variant}):", len(gis_records))
        print(f"[{contract_id}] Well log records ({variant}):", len(well_records))
        print(f"[{contract_id}] Docs content records ({variant}):", len(docs_records))

    print(f"[{contract_id}] Staging base: {staging_base}")
    print(f"[{contract_id}] Manifests: {manifests_base}")
    return {"gis": gis_total, "well_logs": well_total, "docs_content": docs_total}


def main() -> None:
    args = parse_args()
    out_base = Path(args.out_base)
    default_domain = normalize_domain(args.domain or "generic")

    if args.contracts_file:
        contexts = parse_contracts_file(Path(args.contracts_file), default_domain)
    else:
        base = Path(args.base)
        contract_name = base.name
        contract_id = args.contract_id or infer_contract_id(contract_name)
        contexts = [
            {
                "base": str(base),
                "contract_name": contract_name,
                "contract_id": contract_id,
                "domain": default_domain,
            }
        ]

    per_contract_layout = args.per_contract or bool(args.contracts_file) or bool(args.contract_id) or bool(args.domain)

    totals = {"gis": 0, "well_logs": 0, "docs_content": 0}
    for ctx in contexts:
        result = process_contract(
            base=Path(ctx["base"]),
            out_base=out_base,
            contract_name=ctx["contract_name"],
            contract_id=ctx["contract_id"],
            domain=ctx["domain"],
            per_contract_layout=per_contract_layout,
            include_json=args.include_json,
            emit_both=args.emit_both,
            dry_run=args.dry_run,
        )
        totals["gis"] += result["gis"]
        totals["well_logs"] += result["well_logs"]
        totals["docs_content"] += result["docs_content"]

    if len(contexts) > 1:
        print("Total contracts:", len(contexts))
        print("Total GIS records:", totals["gis"])
        print("Total well log records:", totals["well_logs"])
        print("Total docs content records:", totals["docs_content"])


if __name__ == "__main__":
    main()
