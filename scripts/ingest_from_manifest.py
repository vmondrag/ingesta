#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path
from typing import Dict, List

import requests

SUCCESS_STATES = {"SUCCESS", "SUCCEEDED", "COMPLETED", "DONE", "FINISHED"}
FAIL_STATES = {"FAILED", "ERROR"}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Ingest staged files from a manifest into ingestor-server.")
    p.add_argument("--manifest", required=True, help="CSV manifest path.")
    p.add_argument("--collection", required=True, help="Target collection name.")
    p.add_argument("--ingestor-url", default="http://localhost:8082/v1", help="Base ingestor API URL.")
    p.add_argument("--embedding-dimension", type=int, default=2048, help="Embedding dimension.")
    p.add_argument("--chunk-size", type=int, default=512, help="Chunk size.")
    p.add_argument("--chunk-overlap", type=int, default=80, help="Chunk overlap.")
    p.add_argument("--variant", default="compact", help="Manifest variant filter (compact|full).")
    p.add_argument("--max-files", type=int, default=0, help="Max files to process (0 = all).")
    p.add_argument("--start-index", type=int, default=0, help="Start offset in filtered manifest rows.")
    p.add_argument("--poll-interval", type=int, default=3, help="Polling interval in seconds.")
    p.add_argument("--timeout-per-file", type=int, default=900, help="Timeout per file in seconds.")
    p.add_argument("--results-file", default="", help="Optional output CSV for per-file results.")
    p.add_argument("--contract-id", default="", help="Contract id to attach in custom metadata.")
    p.add_argument("--domain", default="", help="Domain to attach in custom metadata.")
    p.add_argument("--contract-name", default="", help="Contract name to attach in custom metadata.")
    p.add_argument(
        "--enable-custom-metadata",
        action="store_true",
        help="Send contract/domain metadata to ingestor custom_metadata (requires schema support in collection).",
    )
    p.add_argument("--dry-run", action="store_true", help="List files but do not ingest.")
    return p.parse_args()


def create_collection(
    base_url: str,
    collection: str,
    embedding_dimension: int,
    metadata_schema: List[Dict[str, str]] | None = None,
) -> None:
    payload = {
        "collection_name": collection,
        "embedding_dimension": embedding_dimension,
    }
    if metadata_schema:
        payload["metadata_schema"] = metadata_schema
    r = requests.post(f"{base_url}/collection", json=payload, timeout=30)
    if r.status_code in (200, 201):
        return
    # If already exists, continue.
    try:
        data = r.json()
        msg = json.dumps(data, ensure_ascii=False)
    except Exception:
        msg = r.text
    msg_l = msg.lower()
    if "exist" in msg_l or "already" in msg_l:
        return
    r.raise_for_status()


def ingest_file(
    base_url: str,
    staged_path: Path,
    collection: str,
    chunk_size: int,
    chunk_overlap: int,
    metadata_map: Dict[str, str],
) -> str:
    custom_metadata = []
    if metadata_map:
        custom_metadata = [
            {
                "filename": staged_path.name,
                "metadata": metadata_map,
            }
        ]

    metadata = {
        "collection_name": collection,
        "blocking": False,
        "split_options": {
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        },
        "custom_metadata": custom_metadata,
        "generate_summary": False,
    }

    with staged_path.open("rb") as f:
        files = {
            "documents": (staged_path.name, f, "text/plain"),
        }
        data = {"data": json.dumps(metadata, ensure_ascii=False)}
        r = requests.post(f"{base_url}/documents", files=files, data=data, timeout=300)

    if r.status_code >= 400:
        body = r.text.strip()
        raise RuntimeError(f"HTTP {r.status_code} on /documents: {body}")
    body = r.json()
    task_id = body.get("task_id")
    if not task_id:
        raise RuntimeError(f"No task_id in response: {body}")
    return task_id


def wait_task(base_url: str, task_id: str, poll_interval: int, timeout_sec: int) -> Dict[str, str]:
    start = time.time()
    while True:
        r = requests.get(f"{base_url}/status", params={"task_id": task_id}, timeout=30)
        r.raise_for_status()
        body = r.json()
        state = str(body.get("state", "")).upper()
        error = body.get("error", "")

        if state in SUCCESS_STATES:
            return {"state": state, "error": ""}
        if state in FAIL_STATES:
            return {"state": state, "error": str(error)}

        if time.time() - start > timeout_sec:
            return {"state": "TIMEOUT", "error": f"Timeout after {timeout_sec}s"}

        time.sleep(poll_interval)


def load_rows(manifest: Path, variant: str) -> List[Dict[str, str]]:
    with manifest.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        return []

    if "variant" in rows[0]:
        return [r for r in rows if r.get("variant", "compact") == variant]

    # Backward compatibility for old manifests without variant column.
    if variant != "compact":
        return []
    return rows


def build_custom_metadata(
    *,
    row: Dict[str, str],
    arg_contract_id: str,
    arg_domain: str,
    arg_contract_name: str,
) -> Dict[str, str]:
    contract_id = arg_contract_id or row.get("contract_id", "")
    domain = arg_domain or row.get("domain", "")
    contract_name = arg_contract_name or row.get("contract", "")

    out: Dict[str, str] = {}
    if contract_id:
        out["contract_id"] = contract_id
    if domain:
        out["domain"] = domain
    if contract_name:
        out["contract_name"] = contract_name

    # Contractual metadata fields (from docs_contractual manifests)
    ontology_class = row.get("ontology_class", "")
    contract_lifecycle = row.get("contract_lifecycle", "")
    contract_type = row.get("contract_type", "")
    if ontology_class:
        out["ontology_class"] = ontology_class
    if contract_lifecycle:
        out["contract_lifecycle"] = contract_lifecycle
    if contract_type:
        out["contract_type"] = contract_type
    return out


def write_results(path: Path, rows: List[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[
                "index",
                "doc_id",
                "collection",
                "variant",
                "source_path",
                "staged_path",
                "task_id",
                "state",
                "error",
                "duration_sec",
                "contract",
                "contract_id",
                "domain",
            ],
        )
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    args = parse_args()
    manifest = Path(args.manifest)
    if not manifest.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest}")

    rows = load_rows(manifest, args.variant)
    rows = rows[args.start_index :]
    if args.max_files > 0:
        rows = rows[: args.max_files]

    print(f"Manifest: {manifest}")
    print(f"Rows selected (variant={args.variant}): {len(rows)}")
    print(f"Collection: {args.collection}")
    print(f"Ingestor: {args.ingestor_url}")

    if args.dry_run:
        for i, r in enumerate(rows[:10], start=1):
            print(f"[{i}] {r.get('staged_path', '')}")
        print("Dry-run finished.")
        return

    metadata_schema = None
    if args.enable_custom_metadata:
        metadata_schema = [
            {"name": "contract_id", "type": "string"},
            {"name": "domain", "type": "string"},
            {"name": "contract_name", "type": "string"},
            {"name": "ontology_class", "type": "string"},
            {"name": "contract_lifecycle", "type": "string"},
            {"name": "contract_type", "type": "string"},
        ]
    create_collection(args.ingestor_url, args.collection, args.embedding_dimension, metadata_schema=metadata_schema)

    results: List[Dict[str, str]] = []
    ok = 0
    fail = 0

    for idx, row in enumerate(rows, start=1 + args.start_index):
        staged_path = Path(row["staged_path"])
        contract_name = row.get("contract", "")
        contract_id = row.get("contract_id", "")
        domain = row.get("domain", "")

        if not staged_path.exists():
            fail += 1
            results.append(
                {
                    "index": str(idx),
                    "doc_id": row.get("doc_id", ""),
                    "collection": args.collection,
                    "variant": args.variant,
                    "source_path": row.get("source_path", ""),
                    "staged_path": str(staged_path),
                    "task_id": "",
                    "state": "MISSING",
                    "error": "staged file not found",
                    "duration_sec": "0",
                    "contract": args.contract_name or contract_name,
                    "contract_id": args.contract_id or contract_id,
                    "domain": args.domain or domain,
                }
            )
            print(f"[{idx}] MISSING {staged_path}")
            continue

        t0 = time.time()
        task_id = ""
        state = ""
        error = ""

        try:
            custom_metadata: Dict[str, str] = {}
            if args.enable_custom_metadata:
                custom_metadata = build_custom_metadata(
                    row=row,
                    arg_contract_id=args.contract_id,
                    arg_domain=args.domain,
                    arg_contract_name=args.contract_name,
                )
            task_id = ingest_file(
                base_url=args.ingestor_url,
                staged_path=staged_path,
                collection=args.collection,
                chunk_size=args.chunk_size,
                chunk_overlap=args.chunk_overlap,
                metadata_map=custom_metadata,
            )
            task = wait_task(args.ingestor_url, task_id, args.poll_interval, args.timeout_per_file)
            state = task.get("state", "")
            error = task.get("error", "")
        except Exception as exc:
            state = "ERROR"
            error = str(exc)

        duration = int(time.time() - t0)
        if state in SUCCESS_STATES:
            ok += 1
            print(f"[{idx}] OK {staged_path.name} task={task_id} ({duration}s)")
        else:
            fail += 1
            print(f"[{idx}] FAIL {staged_path.name} task={task_id} state={state} err={error}")

        results.append(
            {
                "index": str(idx),
                "doc_id": row.get("doc_id", ""),
                "collection": args.collection,
                "variant": args.variant,
                "source_path": row.get("source_path", ""),
                "staged_path": str(staged_path),
                "task_id": task_id,
                "state": state,
                "error": error,
                "duration_sec": str(duration),
                "contract": args.contract_name or contract_name,
                "contract_id": args.contract_id or contract_id,
                "domain": args.domain or domain,
            }
        )

    if args.results_file:
        results_path = Path(args.results_file)
    else:
        stamp = int(time.time())
        results_path = Path(f"/home/user/ingesta/logs/{manifest.stem}_{args.collection}_{args.variant}_{stamp}.csv")

    write_results(results_path, results)

    print("Summary:")
    print("  success:", ok)
    print("  failed:", fail)
    print("  results:", results_path)


if __name__ == "__main__":
    main()
