#!/usr/bin/env bash
set -euo pipefail

OUT_BASE="${OUT_BASE:-/home/user/ingesta}"
INGESTOR_URL="${INGESTOR_URL:-http://localhost:8082/v1}"
EMBEDDING_DIMENSION="${EMBEDDING_DIMENSION:-2048}"
CHUNK_SIZE="${CHUNK_SIZE:-700}"
CHUNK_OVERLAP="${CHUNK_OVERLAP:-120}"
VARIANT="${VARIANT:-compact}"
MANIFEST="${MANIFEST:-$OUT_BASE/manifests/docs_visual_interpretation_manifest.csv}"
COLLECTION="${COLLECTION:-docs_visual_interpretation}"
ENABLE_CUSTOM_METADATA="${ENABLE_CUSTOM_METADATA:-1}"

if [[ ! -f "$MANIFEST" ]]; then
  echo "Manifest no encontrado: $MANIFEST"
  exit 1
fi

CMD=(
  python3 "$OUT_BASE/scripts/ingest_from_manifest.py"
  --manifest "$MANIFEST"
  --collection "$COLLECTION"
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
