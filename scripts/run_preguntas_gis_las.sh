#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--nim-avanzadas-035" ]]; then
  shift
  exec python3 /home/user/ingesta/scripts/consulta_nim_avanzadas_035.py "$@"
fi

if [[ "${1:-}" == "--las-citas-3" ]]; then
  shift
  exec python3 /home/user/ingesta/scripts/consulta_gis_las_nim.py \
    --collections well_logs \
    --questions-file /home/user/ingesta/questions/las_citas_3.txt \
    "$@"
fi

exec python3 /home/user/ingesta/scripts/consulta_gis_las_nim.py "$@"
