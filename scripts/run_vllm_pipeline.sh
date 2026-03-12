#!/usr/bin/env bash
# run_vllm_pipeline.sh - End-to-end VLLM pipeline for visual document interpretation
#
# Orchestrates: find_key_pdfs -> detect_vision -> interpret_with_ollama_vllm
#               -> prepare_visual_manifest -> ingest to NIM RAG
#
# Usage:
#   bash ingesta/scripts/run_vllm_pipeline.sh
#   DRY_RUN=1 bash ingesta/scripts/run_vllm_pipeline.sh
#   SKIP_INGEST=1 bash ingesta/scripts/run_vllm_pipeline.sh
#   OLLAMA_MODEL=qwen3.5:397b-cloud bash ingesta/scripts/run_vllm_pipeline.sh
#   MAX_VLLM_DOCS=5 bash ingesta/scripts/run_vllm_pipeline.sh
#
# Solo contractual (omitir geocientific):
#   SKIP_GEO_PIPELINE=1 bash ingesta/scripts/run_vllm_pipeline.sh
#
# Solo geocientific (omitir contractual):
#   SKIP_CONTRACT_PIPELINE=1 bash ingesta/scripts/run_vllm_pipeline.sh
set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
OUT_BASE="${OUT_BASE:-/home/user/ingesta}"
LIST_FILE="${LIST_FILE:-$OUT_BASE/LISTA_INGESTA_DIRECTORIOS.md}"
ENV_FILE="${ENV_FILE:-$OUT_BASE/.env}"
SCRIPTS="$OUT_BASE/scripts"
INGESTOR_URL="${INGESTOR_URL:-http://localhost:8082/v1}"
EMBEDDING_DIMENSION="${EMBEDDING_DIMENSION:-2048}"

# VLLM settings (can be overridden from .env or environment)
OLLAMA_MODEL="${OLLAMA_MODEL:-}"
VLLM_DPI="${VLLM_DPI:-200}"
VLLM_SELECT_PAGES="${VLLM_SELECT_PAGES:-auto}"
VLLM_MAX_PAGES_PER_DOC="${VLLM_MAX_PAGES_PER_DOC:-30}"
VLLM_MAX_TOKENS="${VLLM_MAX_TOKENS:-4096}"
VLLM_RETRY_COUNT="${VLLM_RETRY_COUNT:-5}"
VLLM_RETRY_DELAY="${VLLM_RETRY_DELAY:-15.0}"
MAX_VLLM_DOCS="${MAX_VLLM_DOCS:-0}"

# Pipeline control
DRY_RUN="${DRY_RUN:-0}"
SKIP_FIND_KEY="${SKIP_FIND_KEY:-0}"
MIN_VALUE_SCORE="${MIN_VALUE_SCORE:-4}"
VISION_THRESHOLD="${VISION_THRESHOLD:-5}"
TOP_N="${TOP_N:-20}"

# Geocientific pipeline control (Phases 3/4/5/6)
SKIP_GEO_PIPELINE="${SKIP_GEO_PIPELINE:-0}"
SKIP_DETECT="${SKIP_DETECT:-$SKIP_GEO_PIPELINE}"
SKIP_GEO_INTERPRET="${SKIP_GEO_INTERPRET:-$SKIP_GEO_PIPELINE}"
SKIP_GEO_NORMALIZE="${SKIP_GEO_NORMALIZE:-$SKIP_GEO_PIPELINE}"
SKIP_GEO_INGEST="${SKIP_GEO_INGEST:-$SKIP_GEO_PIPELINE}"

# Legacy aliases: SKIP_INTERPRET/SKIP_NORMALIZE/SKIP_INGEST still work for geo phases
# but no longer affect contractual phases
if [[ "${SKIP_INTERPRET:-}" == "1" ]]; then SKIP_GEO_INTERPRET=1; fi
if [[ "${SKIP_NORMALIZE:-}" == "1" ]]; then SKIP_GEO_NORMALIZE=1; fi
if [[ "${SKIP_INGEST:-}" == "1" ]]; then SKIP_GEO_INGEST=1; fi

# Visual collection chunking
VISUAL_CHUNK_SIZE="${VISUAL_CHUNK_SIZE:-700}"
VISUAL_CHUNK_OVERLAP="${VISUAL_CHUNK_OVERLAP:-120}"

# Contract pipeline settings
ENABLE_CONTRACT_SCORING="${ENABLE_CONTRACT_SCORING:-1}"
MIN_CONTRACT_VALUE="${MIN_CONTRACT_VALUE:-3}"
SKIP_CONTRACT_PIPELINE="${SKIP_CONTRACT_PIPELINE:-0}"
CONTRACT_CHUNK_SIZE="${CONTRACT_CHUNK_SIZE:-600}"
CONTRACT_CHUNK_OVERLAP="${CONTRACT_CHUNK_OVERLAP:-100}"
CONTRACT_MODEL="${CONTRACT_MODEL:-}"  # defaults to OLLAMA_MODEL_AGENTIC from .env

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
mkdir -p "$OUT_BASE/logs" "$OUT_BASE/analysis_vllm"
TS="$(date +%Y%m%d_%H%M%S)"
RUN_LOG="$OUT_BASE/logs/vllm_pipeline_${TS}.log"

# Tee output to log file. Skip tee when stdout is not a terminal (nohup mode)
# to avoid SIGPIPE issues with the tee subprocess dying.
if [[ -t 1 ]]; then
  exec > >(tee -a "$RUN_LOG") 2>&1
else
  exec >> "$RUN_LOG" 2>&1
fi

echo "================================================================"
echo " VLLM Pipeline - Interpretacion Visual con Ollama Cloud"
echo " $(date -Is)"
echo "================================================================"
echo ""
echo "Config:"
echo "  LIST_FILE=$LIST_FILE"
echo "  ENV_FILE=$ENV_FILE"
echo "  DRY_RUN=$DRY_RUN"
echo "  MAX_VLLM_DOCS=$MAX_VLLM_DOCS"
echo "  VLLM_DPI=$VLLM_DPI"
echo "  VLLM_SELECT_PAGES=$VLLM_SELECT_PAGES"
echo "  VLLM_MAX_PAGES_PER_DOC=$VLLM_MAX_PAGES_PER_DOC"
echo "  VLLM_RETRY_COUNT=$VLLM_RETRY_COUNT"
echo "  VLLM_RETRY_DELAY=$VLLM_RETRY_DELAY"
echo "  MIN_VALUE_SCORE=$MIN_VALUE_SCORE"
echo "  VISION_THRESHOLD=$VISION_THRESHOLD"
echo "  --- Geocientific pipeline ---"
echo "  SKIP_GEO_PIPELINE=$SKIP_GEO_PIPELINE"
echo "  SKIP_DETECT=$SKIP_DETECT"
echo "  SKIP_GEO_INTERPRET=$SKIP_GEO_INTERPRET"
echo "  SKIP_GEO_NORMALIZE=$SKIP_GEO_NORMALIZE"
echo "  SKIP_GEO_INGEST=$SKIP_GEO_INGEST"
echo "  --- Contract pipeline ---"
echo "  ENABLE_CONTRACT_SCORING=$ENABLE_CONTRACT_SCORING"
echo "  MIN_CONTRACT_VALUE=$MIN_CONTRACT_VALUE"
echo "  SKIP_CONTRACT_PIPELINE=$SKIP_CONTRACT_PIPELINE"
echo ""

if [[ ! -f "$LIST_FILE" ]]; then
  echo "ERROR: Lista de directorios no encontrada: $LIST_FILE"
  exit 1
fi

if [[ ! -f "$ENV_FILE" ]]; then
  echo "WARN: .env no encontrado: $ENV_FILE"
fi

# ---------------------------------------------------------------------------
# Phase 1: Classify contracts
# ---------------------------------------------------------------------------
echo "[$(date -Is)] === FASE 1: Clasificacion de contratos ==="
CLASS_JSON="$OUT_BASE/logs/vllm_clasificacion_${TS}.json"
python3 "$SCRIPTS/classify_contracts.py" \
  --list-file "$LIST_FILE" \
  --output-json "$CLASS_JSON" \
  --print-summary
echo ""

# ---------------------------------------------------------------------------
# Phase 2: Find key PDFs
# ---------------------------------------------------------------------------
if [[ "$SKIP_FIND_KEY" != "1" ]]; then
  echo "[$(date -Is)] === FASE 2: Identificacion de PDFs clave ==="
  FIND_KEY_CMD=(
    python3 "$SCRIPTS/find_key_pdfs.py"
    --list-file "$LIST_FILE"
    --classification-json "$CLASS_JSON"
    --out-base "$OUT_BASE"
    --top-n "$TOP_N"
    --min-value-score "$MIN_VALUE_SCORE"
    --vision-threshold "$VISION_THRESHOLD"
    --min-contract-value "$MIN_CONTRACT_VALUE"
  )
  if [[ "$ENABLE_CONTRACT_SCORING" == "1" ]]; then
    FIND_KEY_CMD+=(--enable-contract-scoring)
  fi
  if [[ "$DRY_RUN" == "1" ]]; then
    FIND_KEY_CMD+=(--dry-run)
  fi
  "${FIND_KEY_CMD[@]}"
  echo ""
else
  echo "[$(date -Is)] SKIP_FIND_KEY=1, se omite fase 2"
fi

# Find the latest vision candidates list
VISION_CANDIDATES_LIST=$(ls -t "$OUT_BASE/logs/vision_candidates_paths_"*.txt 2>/dev/null | head -1 || true)

if [[ -z "$VISION_CANDIDATES_LIST" && "$DRY_RUN" != "1" ]]; then
  echo "WARN: No se encontro lista de vision candidates. Verificar find_key_pdfs.py output."
fi

# ---------------------------------------------------------------------------
# Phase 3: Detect vision-required (on manifest if available)
# ---------------------------------------------------------------------------
if [[ "$SKIP_DETECT" != "1" ]]; then
  echo "[$(date -Is)] === FASE 3: Deteccion vision-required (opcional sobre manifest) ==="
  DOCS_MANIFEST="$OUT_BASE/manifests/docs_content_manifest.csv"
  if [[ -f "$DOCS_MANIFEST" ]]; then
    DETECT_CMD=(
      python3 "$SCRIPTS/detect_vision_required.py"
      --manifest "$DOCS_MANIFEST"
      --threshold "$VISION_THRESHOLD"
      --output-json "$OUT_BASE/logs/vllm_vision_required_${TS}.json"
      --output-csv "$OUT_BASE/logs/vllm_vision_required_${TS}.csv"
    )
    if [[ "$DRY_RUN" == "1" ]]; then
      DETECT_CMD+=(--dry-run)
    fi
    DETECT_CMD+=(--enable-value-scoring)
    "${DETECT_CMD[@]}" || echo "  [WARN] detect_vision_required.py fallo (no fatal, se continua con find_key_pdfs output)"
  else
    echo "  No existe docs_content_manifest.csv global, se omite deteccion sobre manifest."
    echo "  Se usara directamente la lista de find_key_pdfs.py."
  fi
  echo ""
else
  echo "[$(date -Is)] SKIP_DETECT=1, se omite fase 3"
fi

# ---------------------------------------------------------------------------
# Phase 4: Interpret with Ollama VLLM
# ---------------------------------------------------------------------------
if [[ "$SKIP_GEO_INTERPRET" != "1" ]]; then
  echo "[$(date -Is)] === FASE 4: Interpretacion VLLM con Ollama Cloud ==="

  if [[ -z "$VISION_CANDIDATES_LIST" ]]; then
    echo "  ERROR: No hay lista de candidatos para interpretar."
    echo "  Ejecute primero find_key_pdfs.py o proporcione una lista manualmente."
  else
    INTERPRET_CMD=(
      python3 "$SCRIPTS/interpret_with_ollama_vllm.py"
      --input-list "$VISION_CANDIDATES_LIST"
      --output-dir "$OUT_BASE/analysis_vllm"
      --env-file "$ENV_FILE"
      --dpi "$VLLM_DPI"
      --max-pages-per-doc "$VLLM_MAX_PAGES_PER_DOC"
      --max-tokens "$VLLM_MAX_TOKENS"
      --select-pages "$VLLM_SELECT_PAGES"
      --retry-count "$VLLM_RETRY_COUNT"
      --retry-delay "$VLLM_RETRY_DELAY"
      --resume
      --verbose
    )
    if [[ -n "$OLLAMA_MODEL" ]]; then
      INTERPRET_CMD+=(--model "$OLLAMA_MODEL")
    fi
    if [[ "$MAX_VLLM_DOCS" -gt 0 ]]; then
      INTERPRET_CMD+=(--max-docs "$MAX_VLLM_DOCS")
    fi
    if [[ "$DRY_RUN" == "1" ]]; then
      INTERPRET_CMD+=(--dry-run)
    fi
    "${INTERPRET_CMD[@]}"
  fi
  echo ""
else
  echo "[$(date -Is)] SKIP_GEO_INTERPRET=1, se omite fase 4 (geocientific)"
fi

# ---------------------------------------------------------------------------
# Phase 5: Normalize to manifest
# ---------------------------------------------------------------------------
if [[ "$SKIP_GEO_NORMALIZE" != "1" ]]; then
  echo "[$(date -Is)] === FASE 5: Normalizacion a manifest ==="

  ANALYSIS_DIR="$OUT_BASE/analysis_vllm"
  if [[ -d "$ANALYSIS_DIR" ]] && ls "$ANALYSIS_DIR"/*/*.json 1>/dev/null 2>&1; then
    NORMALIZE_CMD=(
      python3 "$SCRIPTS/prepare_visual_interpretation_manifest.py"
      --analysis-dir "$ANALYSIS_DIR"
      --out-base "$OUT_BASE"
      --provider-default "ollama-vllm"
    )
    # Use docs_content manifest for metadata fallback if available
    DOCS_MANIFEST="$OUT_BASE/manifests/docs_content_manifest.csv"
    if [[ -f "$DOCS_MANIFEST" ]]; then
      NORMALIZE_CMD+=(--docs-content-manifest "$DOCS_MANIFEST")
    fi
    if [[ "$DRY_RUN" == "1" ]]; then
      NORMALIZE_CMD+=(--dry-run)
    fi
    "${NORMALIZE_CMD[@]}"
  else
    echo "  No se encontraron archivos JSON de analisis VLLM en $ANALYSIS_DIR"
    echo "  Ejecute primero la fase de interpretacion."
  fi
  echo ""
else
  echo "[$(date -Is)] SKIP_GEO_NORMALIZE=1, se omite fase 5 (geocientific)"
fi

# ---------------------------------------------------------------------------
# Phase 6: Ingest to NIM RAG
# ---------------------------------------------------------------------------
if [[ "$SKIP_GEO_INGEST" != "1" ]]; then
  echo "[$(date -Is)] === FASE 6: Ingesta a NIM RAG ==="

  VISUAL_MANIFEST="$OUT_BASE/manifests/docs_visual_interpretation_manifest.csv"
  if [[ -f "$VISUAL_MANIFEST" ]]; then
    INGEST_CMD=(
      python3 "$SCRIPTS/ingest_from_manifest.py"
      --manifest "$VISUAL_MANIFEST"
      --collection "docs_visual_interpretation"
      --ingestor-url "$INGESTOR_URL"
      --embedding-dimension "$EMBEDDING_DIMENSION"
      --chunk-size "$VISUAL_CHUNK_SIZE"
      --chunk-overlap "$VISUAL_CHUNK_OVERLAP"
      --enable-custom-metadata
      --results-file "$OUT_BASE/logs/vllm_ingest_results_${TS}.csv"
    )
    if [[ "$DRY_RUN" == "1" ]]; then
      INGEST_CMD+=(--dry-run)
    fi
    "${INGEST_CMD[@]}"
  else
    echo "  No se encontro manifest de interpretacion visual: $VISUAL_MANIFEST"
    echo "  Ejecute primero las fases de interpretacion y normalizacion."
  fi
  echo ""
else
  echo "[$(date -Is)] SKIP_GEO_INGEST=1, se omite fase 6 (geocientific)"
fi

# ---------------------------------------------------------------------------
# Contract Pipeline (Phases 4C, 5C, 6C) - Contractual document ingestion
# ---------------------------------------------------------------------------
if [[ "$SKIP_CONTRACT_PIPELINE" != "1" && "$ENABLE_CONTRACT_SCORING" == "1" ]]; then
  CONTRACT_CANDIDATES_LIST=$(ls -t "$OUT_BASE/logs/contract_candidates_paths_"*.txt 2>/dev/null | head -1 || true)

  if [[ -n "$CONTRACT_CANDIDATES_LIST" ]]; then
    CONTRACT_COUNT=$(wc -l < "$CONTRACT_CANDIDATES_LIST" 2>/dev/null || echo 0)
    if [[ "$CONTRACT_COUNT" -gt 0 ]]; then
      echo ""
      echo "[$(date -Is)] === FASE 4C: Interpretacion VLLM de documentos contractuales ==="
      echo "  Candidatos contractuales: $CONTRACT_COUNT"

      # Determine contract model (prefer agentic model for contract analysis)
      if [[ -n "$CONTRACT_MODEL" ]]; then
        C_MODEL="$CONTRACT_MODEL"
      elif [[ -f "$ENV_FILE" ]]; then
        C_MODEL=$(grep -oP 'OLLAMA_MODEL_AGENTIC=\K.*' "$ENV_FILE" 2>/dev/null || echo "")
      fi
      C_MODEL="${C_MODEL:-${OLLAMA_MODEL:-}}"

      SKIP_CONTRACT_INTERPRET="${SKIP_CONTRACT_INTERPRET:-0}"
      if [[ "$SKIP_CONTRACT_INTERPRET" != "1" ]]; then
        CONTRACT_INTERPRET_CMD=(
          python3 "$SCRIPTS/interpret_with_ollama_vllm.py"
          --input-list "$CONTRACT_CANDIDATES_LIST"
          --output-dir "$OUT_BASE/analysis_vllm_contractual"
          --env-file "$ENV_FILE"
          --dpi "$VLLM_DPI"
          --max-pages-per-doc "$VLLM_MAX_PAGES_PER_DOC"
          --max-tokens "$VLLM_MAX_TOKENS"
          --retry-count "$VLLM_RETRY_COUNT"
          --retry-delay "$VLLM_RETRY_DELAY"
          --contract-mode
          --resume
          --verbose
        )
        if [[ -n "$C_MODEL" ]]; then
          CONTRACT_INTERPRET_CMD+=(--model "$C_MODEL")
        fi
        if [[ "$MAX_VLLM_DOCS" -gt 0 ]]; then
          CONTRACT_INTERPRET_CMD+=(--max-docs "$MAX_VLLM_DOCS")
        fi
        if [[ "$DRY_RUN" == "1" ]]; then
          CONTRACT_INTERPRET_CMD+=(--dry-run)
        fi
        "${CONTRACT_INTERPRET_CMD[@]}"
      fi
      echo ""

      # Phase 5C: Normalize contractual results
      SKIP_CONTRACT_NORMALIZE="${SKIP_CONTRACT_NORMALIZE:-0}"
      echo "[$(date -Is)] === FASE 5C: Normalizacion manifest contractual ==="
      CONTRACT_ANALYSIS_DIR="$OUT_BASE/analysis_vllm_contractual"
      if [[ "$SKIP_CONTRACT_NORMALIZE" != "1" ]] && [[ -d "$CONTRACT_ANALYSIS_DIR" ]]; then
        CONTRACT_NORMALIZE_CMD=(
          python3 "$SCRIPTS/prepare_visual_interpretation_manifest.py"
          --analysis-dir "$CONTRACT_ANALYSIS_DIR"
          --out-base "$OUT_BASE"
          --provider-default "ollama-vllm-contract"
          --contract-mode
        )
        DOCS_MANIFEST="$OUT_BASE/manifests/docs_content_manifest.csv"
        if [[ -f "$DOCS_MANIFEST" ]]; then
          CONTRACT_NORMALIZE_CMD+=(--docs-content-manifest "$DOCS_MANIFEST")
        fi
        if [[ "$DRY_RUN" == "1" ]]; then
          CONTRACT_NORMALIZE_CMD+=(--dry-run)
        fi
        "${CONTRACT_NORMALIZE_CMD[@]}"
      fi
      echo ""

      # Phase 6C: Ingest contractual to NIM RAG
      SKIP_CONTRACT_INGEST="${SKIP_CONTRACT_INGEST:-0}"
      if [[ "$SKIP_CONTRACT_INGEST" != "1" ]]; then
        echo "[$(date -Is)] === FASE 6C: Ingesta contractual a NIM RAG ==="
        CONTRACT_MANIFEST="$OUT_BASE/manifests/docs_contractual_manifest.csv"
        if [[ -f "$CONTRACT_MANIFEST" ]]; then
          CONTRACT_INGEST_CMD=(
            python3 "$SCRIPTS/ingest_from_manifest.py"
            --manifest "$CONTRACT_MANIFEST"
            --collection "docs_contractual"
            --ingestor-url "$INGESTOR_URL"
            --embedding-dimension "$EMBEDDING_DIMENSION"
            --chunk-size "$CONTRACT_CHUNK_SIZE"
            --chunk-overlap "$CONTRACT_CHUNK_OVERLAP"
            --enable-custom-metadata
            --results-file "$OUT_BASE/logs/contractual_ingest_results_${TS}.csv"
          )
          if [[ "$DRY_RUN" == "1" ]]; then
            CONTRACT_INGEST_CMD+=(--dry-run)
          fi
          "${CONTRACT_INGEST_CMD[@]}"
        else
          echo "  No se encontro manifest contractual: $CONTRACT_MANIFEST"
        fi
        echo ""
      fi
    else
      echo "[$(date -Is)] No hay candidatos contractuales (archivo vacio)."
    fi
  else
    echo "[$(date -Is)] No se encontro lista de candidatos contractuales. Se omite pipeline contractual."
  fi
else
  echo "[$(date -Is)] Pipeline contractual deshabilitado (SKIP_CONTRACT_PIPELINE=1 o ENABLE_CONTRACT_SCORING=0)"
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
echo "================================================================"
echo " Pipeline VLLM finalizado"
echo " $(date -Is)"
echo " Log: $RUN_LOG"
echo "================================================================"
echo ""
echo "Archivos generados:"
echo "  Clasificacion: $CLASS_JSON"
[[ -n "${VISION_CANDIDATES_LIST:-}" ]] && echo "  Candidatos vision: $VISION_CANDIDATES_LIST"
[[ -n "${CONTRACT_CANDIDATES_LIST:-}" ]] && echo "  Candidatos contractuales: $CONTRACT_CANDIDATES_LIST"
echo "  Analisis VLLM geocientífico: $OUT_BASE/analysis_vllm/"
echo "  Analisis VLLM contractual: $OUT_BASE/analysis_vllm_contractual/"
echo "  Log completo: $RUN_LOG"
