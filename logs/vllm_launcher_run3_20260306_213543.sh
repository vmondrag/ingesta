#!/usr/bin/env bash
set -euo pipefail
export OUT_BASE="/home/user/ingesta"
export LIST_FILE="/home/user/ingesta/LISTA_INGESTA_RUN3.md"
export MAX_VLLM_DOCS="0"
export SKIP_INGEST="0"
export DRY_RUN="0"
export VLLM_SELECT_PAGES="auto"
export VLLM_MAX_PAGES_PER_DOC="30"
export VLLM_DPI="200"
export VLLM_RETRY_COUNT="5"
export VLLM_RETRY_DELAY="15.0"

echo '================================================================'
echo ' VLLM Pipeline RUN 3 (nohup background)'
echo " Inicio: $(date -Is)"
echo ' 15 contratos pendientes - /mnt/RepositorioGG/Contratos VT/'
echo '================================================================'
echo ''

bash /home/user/ingesta/scripts/run_vllm_pipeline.sh

echo ''
echo '================================================================'
echo " Fin: $(date -Is)"
echo '================================================================'
