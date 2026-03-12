#!/usr/bin/env bash
set -euo pipefail

exec python3 /home/user/ingesta/scripts/diagnostico_citas_raw.py "$@"
