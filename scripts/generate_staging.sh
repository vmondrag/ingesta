#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="/mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON"
OUT_BASE="/home/user/ingesta"

python3 "$OUT_BASE/scripts/generate_staging.py" \
  --base "$BASE_DIR" \
  --out-base "$OUT_BASE" \
  "$@"
