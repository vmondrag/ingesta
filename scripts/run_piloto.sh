#!/usr/bin/env bash
set -euo pipefail

OUT_BASE="${OUT_BASE:-/home/user/ingesta}"
LIST_FILE="${LIST_FILE:-$OUT_BASE/LISTA_INGESTA_DIRECTORIOS.md}"
PILOT_FILE="${PILOT_FILE:-$OUT_BASE/config/pilot_contracts.txt}"
DOMAINS_JSON="${DOMAINS_JSON:-$OUT_BASE/config/domains.json}"
INGESTOR_URL="${INGESTOR_URL:-http://localhost:8082/v1}"
EMBEDDING_DIMENSION="${EMBEDDING_DIMENSION:-2048}"
VARIANT="${VARIANT:-compact}"
MAX_FILES_PER_MANIFEST="${MAX_FILES_PER_MANIFEST:-0}"
SKIP_INGEST="${SKIP_INGEST:-0}"
DRY_RUN="${DRY_RUN:-0}"
ENABLE_CUSTOM_METADATA="${ENABLE_CUSTOM_METADATA:-1}"
ENABLE_VISION_DETECTOR="${ENABLE_VISION_DETECTOR:-0}"
EMIT_VISION_PLACEHOLDERS="${EMIT_VISION_PLACEHOLDERS:-0}"
ENABLE_VISION_INGEST="${ENABLE_VISION_INGEST:-0}"
VISION_THRESHOLD="${VISION_THRESHOLD:-5}"
VISION_PAGES_THRESHOLD="${VISION_PAGES_THRESHOLD:-40}"
VISION_CHARS_PER_PAGE_THRESHOLD="${VISION_CHARS_PER_PAGE_THRESHOLD:-1200}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)
      DRY_RUN="1"
      shift
      ;;
    --skip-ingest)
      SKIP_INGEST="1"
      shift
      ;;
    --max-files)
      MAX_FILES_PER_MANIFEST="${2:-0}"
      shift 2
      ;;
    --enable-custom-metadata)
      ENABLE_CUSTOM_METADATA="1"
      shift
      ;;
    --disable-custom-metadata)
      ENABLE_CUSTOM_METADATA="0"
      shift
      ;;
    *)
      echo "Argumento no soportado: $1"
      echo "Uso: $0 [--dry-run] [--skip-ingest] [--max-files N] [--enable-custom-metadata|--disable-custom-metadata]"
      exit 1
      ;;
  esac
done

mkdir -p "$OUT_BASE/logs"
TS="$(date +%Y%m%d_%H%M%S)"
CLASS_JSON="$OUT_BASE/logs/piloto_clasificacion_${TS}.json"
PLAN_TSV="$OUT_BASE/logs/piloto_plan_${TS}.tsv"
RUN_LOG="$OUT_BASE/logs/piloto_run_${TS}.log"
PILOT_RUN_TAG="${PILOT_RUN_TAG:-$TS}"
COLLECTION_SUFFIX="${COLLECTION_SUFFIX:-_pilot_${PILOT_RUN_TAG}}"

exec > >(tee -a "$RUN_LOG") 2>&1

echo "[$(date -Is)] Inicio piloto multi-contrato"
echo "[$(date -Is)] LIST_FILE=$LIST_FILE"
echo "[$(date -Is)] PILOT_FILE=$PILOT_FILE"
echo "[$(date -Is)] DRY_RUN=$DRY_RUN SKIP_INGEST=$SKIP_INGEST MAX_FILES_PER_MANIFEST=$MAX_FILES_PER_MANIFEST"
echo "[$(date -Is)] COLLECTION_SUFFIX=$COLLECTION_SUFFIX"
echo "[$(date -Is)] ENABLE_CUSTOM_METADATA=$ENABLE_CUSTOM_METADATA"
echo "[$(date -Is)] ENABLE_VISION_DETECTOR=$ENABLE_VISION_DETECTOR EMIT_VISION_PLACEHOLDERS=$EMIT_VISION_PLACEHOLDERS ENABLE_VISION_INGEST=$ENABLE_VISION_INGEST"
echo "[$(date -Is)] VISION_THRESHOLD=$VISION_THRESHOLD VISION_PAGES_THRESHOLD=$VISION_PAGES_THRESHOLD VISION_CHARS_PER_PAGE_THRESHOLD=$VISION_CHARS_PER_PAGE_THRESHOLD"

if [[ ! -f "$LIST_FILE" ]]; then
  echo "Lista no encontrada: $LIST_FILE"
  exit 1
fi
if [[ ! -f "$PILOT_FILE" ]]; then
  echo "Pilot file no encontrado: $PILOT_FILE"
  exit 1
fi
if [[ ! -f "$DOMAINS_JSON" ]]; then
  echo "Domains config no encontrado: $DOMAINS_JSON"
  exit 1
fi

python3 "$OUT_BASE/scripts/classify_contracts.py" \
  --list-file "$LIST_FILE" \
  --output-json "$CLASS_JSON" \
  --print-summary

python3 - "$CLASS_JSON" "$PILOT_FILE" "$DOMAINS_JSON" "$PLAN_TSV" <<'PY'
import json
import sys
from pathlib import Path

class_json = Path(sys.argv[1])
pilot_file = Path(sys.argv[2])
domains_json = Path(sys.argv[3])
plan_tsv = Path(sys.argv[4])

payload = json.loads(class_json.read_text(encoding="utf-8"))
domains = json.loads(domains_json.read_text(encoding="utf-8"))
contracts = payload.get("contracts", [])

by_path = {c.get("path", ""): c for c in contracts}
by_name = {c.get("contract_name", ""): c for c in contracts}

lines = []
for raw in pilot_file.read_text(encoding="utf-8").splitlines():
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    rec = by_path.get(line)
    if rec is None:
        rec = by_name.get(Path(line).name)
    if rec is None:
        print(f"[WARN] No encontrado en clasificación: {line}", file=sys.stderr)
        continue
    if not rec.get("exists", False):
        print(f"[WARN] Directorio no existe, se omite: {rec.get('path','')}", file=sys.stderr)
        continue

    domain = rec.get("domain", "generic")
    cfg = domains.get(domain, domains.get("generic", {"chunk_size": 512, "chunk_overlap": 80}))
    chunk_size = int(cfg.get("chunk_size", 512))
    chunk_overlap = int(cfg.get("chunk_overlap", 80))
    counts = rec.get("counts", {})
    tier = int(rec.get("tier", 2))
    content_md = int(counts.get("content_md", 0))

    row = [
        rec.get("contract_name", ""),
        rec.get("contract_id", ""),
        domain,
        str(chunk_size),
        str(chunk_overlap),
        rec.get("path", ""),
        str(tier),
        str(content_md),
    ]
    lines.append("\t".join(row))

plan_tsv.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
print(f"Plan piloto generado: {plan_tsv} ({len(lines)} contratos)")
PY

if [[ ! -s "$PLAN_TSV" ]]; then
  echo "Plan piloto vacío. Abortando."
  exit 1
fi

while IFS=$'\t' read -r CONTRACT_NAME CONTRACT_ID DOMAIN CHUNK_SIZE CHUNK_OVERLAP BASE_PATH TIER CONTENT_MD; do
  echo "[$(date -Is)] Contrato=$CONTRACT_ID Domain=$DOMAIN Tier=$TIER base=$BASE_PATH"

  STAGE_CMD=(
    python3 "$OUT_BASE/scripts/generate_staging.py"
    --base "$BASE_PATH"
    --contract-id "$CONTRACT_ID"
    --domain "$DOMAIN"
    --per-contract
  )
  if [[ "$DRY_RUN" == "1" ]]; then
    STAGE_CMD+=(--dry-run)
  fi
  "${STAGE_CMD[@]}"

  DOCS_MANIFEST="$OUT_BASE/manifests/$CONTRACT_ID/docs_content_manifest.csv"
  if [[ "$ENABLE_VISION_DETECTOR" == "1" && -f "$DOCS_MANIFEST" ]]; then
    VISION_JSON="$OUT_BASE/logs/${CONTRACT_ID}_vision_required_${TS}.json"
    VISION_CSV="$OUT_BASE/logs/${CONTRACT_ID}_vision_required_${TS}.csv"
    VISION_LIST="$OUT_BASE/logs/${CONTRACT_ID}_vision_required_${TS}.txt"
    VISION_CMD=(
      python3 "$OUT_BASE/scripts/detect_vision_required.py"
      --manifest "$DOCS_MANIFEST"
      --threshold "$VISION_THRESHOLD"
      --pages-threshold "$VISION_PAGES_THRESHOLD"
      --chars-per-page-threshold "$VISION_CHARS_PER_PAGE_THRESHOLD"
      --output-json "$VISION_JSON"
      --output-csv "$VISION_CSV"
      --output-required-list "$VISION_LIST"
    )
    if [[ "$EMIT_VISION_PLACEHOLDERS" == "1" ]]; then
      VISION_CMD+=(--emit-placeholder-staging)
    fi
    if [[ "$DRY_RUN" == "1" ]]; then
      VISION_CMD+=(--dry-run)
    fi
    "${VISION_CMD[@]}"

    if [[ "$ENABLE_VISION_INGEST" == "1" && "$EMIT_VISION_PLACEHOLDERS" == "1" && "$SKIP_INGEST" != "1" ]]; then
      VISION_MANIFEST="$OUT_BASE/manifests/$CONTRACT_ID/docs_visual_interpretation_manifest.csv"
      if [[ -f "$VISION_MANIFEST" ]]; then
        RESULTS_FILE="$OUT_BASE/logs/${CONTRACT_ID}_docs_visual_interpretation${COLLECTION_SUFFIX}_${TS}.csv"
        VISION_INGEST_CMD=(
          python3 "$OUT_BASE/scripts/ingest_from_manifest.py"
          --manifest "$VISION_MANIFEST"
          --collection "docs_visual_interpretation${COLLECTION_SUFFIX}"
          --variant "$VARIANT"
          --ingestor-url "$INGESTOR_URL"
          --embedding-dimension "$EMBEDDING_DIMENSION"
          --chunk-size "$CHUNK_SIZE"
          --chunk-overlap "$CHUNK_OVERLAP"
          --contract-id "$CONTRACT_ID"
          --domain "$DOMAIN"
          --contract-name "$CONTRACT_NAME"
          --results-file "$RESULTS_FILE"
        )
        if [[ "$ENABLE_CUSTOM_METADATA" == "1" ]]; then
          VISION_INGEST_CMD+=(--enable-custom-metadata)
        fi
        "${VISION_INGEST_CMD[@]}"
      fi
    fi
  fi

  if [[ "$SKIP_INGEST" == "1" ]]; then
    echo "[$(date -Is)] SKIP_INGEST=1, se omite ingesta para $CONTRACT_ID"
    continue
  fi

  for BASE_COLLECTION in gis_metadata well_logs docs_content; do
    TARGET_COLLECTION="${BASE_COLLECTION}${COLLECTION_SUFFIX}"
    MANIFEST="$OUT_BASE/manifests/$CONTRACT_ID/${BASE_COLLECTION}_manifest.csv"
    if [[ ! -f "$MANIFEST" ]]; then
      echo "[$(date -Is)] Manifest no encontrado, se omite: $MANIFEST"
      continue
    fi

    RESULTS_FILE="$OUT_BASE/logs/${CONTRACT_ID}_${TARGET_COLLECTION}_${TS}.csv"
    INGEST_CMD=(
      python3 "$OUT_BASE/scripts/ingest_from_manifest.py"
      --manifest "$MANIFEST"
      --collection "$TARGET_COLLECTION"
      --variant "$VARIANT"
      --ingestor-url "$INGESTOR_URL"
      --embedding-dimension "$EMBEDDING_DIMENSION"
      --chunk-size "$CHUNK_SIZE"
      --chunk-overlap "$CHUNK_OVERLAP"
      --contract-id "$CONTRACT_ID"
      --domain "$DOMAIN"
      --contract-name "$CONTRACT_NAME"
      --results-file "$RESULTS_FILE"
    )
    if [[ "$MAX_FILES_PER_MANIFEST" -gt 0 ]]; then
      INGEST_CMD+=(--max-files "$MAX_FILES_PER_MANIFEST")
    fi
    if [[ "$ENABLE_CUSTOM_METADATA" == "1" ]]; then
      INGEST_CMD+=(--enable-custom-metadata)
    fi
    if [[ "$DRY_RUN" == "1" ]]; then
      INGEST_CMD+=(--dry-run)
    fi
    "${INGEST_CMD[@]}"
  done
done < "$PLAN_TSV"

echo "[$(date -Is)] Piloto finalizado. Log: $RUN_LOG"
