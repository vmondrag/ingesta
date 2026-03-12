#!/usr/bin/env bash
set -euo pipefail

OUT_BASE="/home/user/ingesta"
INGESTOR_URL="${INGESTOR_URL:-http://localhost:8082/v1}"
EMBEDDING_DIMENSION="${EMBEDDING_DIMENSION:-2048}"
CHUNK_SIZE="${CHUNK_SIZE:-512}"
CHUNK_OVERLAP="${CHUNK_OVERLAP:-80}"
VARIANT="${VARIANT:-compact}"
ENABLE_VISUAL_COLLECTION="${ENABLE_VISUAL_COLLECTION:-0}"
VISUAL_MANIFEST="${VISUAL_MANIFEST:-$OUT_BASE/manifests/docs_visual_interpretation_manifest.csv}"
VISUAL_COLLECTION="${VISUAL_COLLECTION:-docs_visual_interpretation}"
ENABLE_CUSTOM_METADATA="${ENABLE_CUSTOM_METADATA:-1}"

python3 "$OUT_BASE/scripts/ingest_from_manifest.py" \
  --manifest "$OUT_BASE/manifests/gis_metadata_manifest.csv" \
  --collection "gis_metadata" \
  --variant "$VARIANT" \
  --ingestor-url "$INGESTOR_URL" \
  --embedding-dimension "$EMBEDDING_DIMENSION" \
  --chunk-size "$CHUNK_SIZE" \
  --chunk-overlap "$CHUNK_OVERLAP"

python3 "$OUT_BASE/scripts/ingest_from_manifest.py" \
  --manifest "$OUT_BASE/manifests/well_logs_manifest.csv" \
  --collection "well_logs" \
  --variant "$VARIANT" \
  --ingestor-url "$INGESTOR_URL" \
  --embedding-dimension "$EMBEDDING_DIMENSION" \
  --chunk-size "$CHUNK_SIZE" \
  --chunk-overlap "$CHUNK_OVERLAP"

python3 "$OUT_BASE/scripts/ingest_from_manifest.py" \
  --manifest "$OUT_BASE/manifests/docs_content_manifest.csv" \
  --collection "docs_content" \
  --variant "$VARIANT" \
  --ingestor-url "$INGESTOR_URL" \
  --embedding-dimension "$EMBEDDING_DIMENSION" \
  --chunk-size "$CHUNK_SIZE" \
  --chunk-overlap "$CHUNK_OVERLAP"

if [[ "$ENABLE_VISUAL_COLLECTION" == "1" && -f "$VISUAL_MANIFEST" ]]; then
  CMD=(
    python3 "$OUT_BASE/scripts/ingest_from_manifest.py"
    --manifest "$VISUAL_MANIFEST"
    --collection "$VISUAL_COLLECTION"
    --variant "$VARIANT"
    --ingestor-url "$INGESTOR_URL"
    --embedding-dimension "$EMBEDDING_DIMENSION"
    --chunk-size "$CHUNK_SIZE"
    --chunk-overlap "$CHUNK_OVERLAP"
  )
  if [[ "$ENABLE_CUSTOM_METADATA" == "1" ]]; then
    CMD+=(--enable-custom-metadata)
  fi
  "${CMD[@]}"
fi
