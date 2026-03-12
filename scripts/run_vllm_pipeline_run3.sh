#!/usr/bin/env bash
# run_vllm_pipeline_run3.sh - Run 3: 15 contratos pendientes de Run 1
#
# Estos contratos tenian 0 PDFs en /mnt/FDATA/F-DATA-PDF/ porque ese
# directorio solo contiene derivados (.pdf.content.md, .pdf.metadata.json).
# Los PDFs originales estan en /mnt/RepositorioGG/Contratos VT/.
#
# Usage:
#   bash ingesta/scripts/run_vllm_pipeline_run3.sh
#   DRY_RUN=1 bash ingesta/scripts/run_vllm_pipeline_run3.sh
#   MAX_VLLM_DOCS=5 bash ingesta/scripts/run_vllm_pipeline_run3.sh
set -euo pipefail

export LIST_FILE="/home/user/ingesta/LISTA_INGESTA_RUN3.md"
export OUT_BASE="/home/user/ingesta"

# VLLM settings (same as Run 2)
export VLLM_RETRY_COUNT="${VLLM_RETRY_COUNT:-5}"
export VLLM_RETRY_DELAY="${VLLM_RETRY_DELAY:-15.0}"
export VLLM_DPI="${VLLM_DPI:-200}"
export VLLM_SELECT_PAGES="${VLLM_SELECT_PAGES:-auto}"
export VLLM_MAX_PAGES_PER_DOC="${VLLM_MAX_PAGES_PER_DOC:-30}"
export VLLM_MAX_TOKENS="${VLLM_MAX_TOKENS:-4096}"

# Pipeline control (can override from environment)
export DRY_RUN="${DRY_RUN:-0}"
export SKIP_INGEST="${SKIP_INGEST:-0}"
export MAX_VLLM_DOCS="${MAX_VLLM_DOCS:-0}"

echo "================================================================"
echo " RUN 3 - 15 contratos pendientes (/mnt/RepositorioGG/Contratos VT/)"
echo " $(date -Is)"
echo " Lista: $LIST_FILE"
echo "================================================================"
echo ""

# Delegate to the main pipeline
exec bash /home/user/ingesta/scripts/run_vllm_pipeline.sh
