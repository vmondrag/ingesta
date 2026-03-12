#!/usr/bin/env bash
set -euo pipefail
export OUT_BASE="/home/user/ingesta"
export MAX_VLLM_DOCS="0"
export SKIP_INGEST="0"
export OLLAMA_MODEL=""
export DRY_RUN="0"
export VLLM_SELECT_PAGES="auto"
export VLLM_MAX_PAGES_PER_DOC="30"
export VLLM_DPI="200"
export VLLM_RETRY_COUNT="5"
export VLLM_RETRY_DELAY="15.0"
export LIST_FILE="/home/user/ingesta/LISTA_INGESTA_SRV_RAG.md"

echo '================================================================'
echo ' VLLM Pipeline (nohup background)'
echo " Inicio: $(date -Is)"
echo ' Config:'
echo "   LIST_FILE=${LIST_FILE:-<default>}"
echo "   MAX_VLLM_DOCS=$MAX_VLLM_DOCS"
echo "   SKIP_INGEST=$SKIP_INGEST"
echo "   OLLAMA_MODEL=${OLLAMA_MODEL:-<from .env>}"
echo "   DRY_RUN=$DRY_RUN"
echo "   VLLM_SELECT_PAGES=$VLLM_SELECT_PAGES"
echo "   VLLM_MAX_PAGES_PER_DOC=$VLLM_MAX_PAGES_PER_DOC"
echo '================================================================'
echo ''

bash /home/user/ingesta/scripts/run_vllm_pipeline.sh

echo ''
echo '================================================================'
echo " Fin: $(date -Is)"
echo '================================================================'
