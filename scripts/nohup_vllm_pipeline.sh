#!/usr/bin/env bash
# nohup_vllm_pipeline.sh - Launch VLLM pipeline in background (survives disconnect)
#
# Usage:
#   bash ingesta/scripts/nohup_vllm_pipeline.sh start
#   bash ingesta/scripts/nohup_vllm_pipeline.sh status
#   bash ingesta/scripts/nohup_vllm_pipeline.sh stop
#   bash ingesta/scripts/nohup_vllm_pipeline.sh tail
#
# Environment overrides (optional):
#   MAX_VLLM_DOCS=5          # Limit docs for testing
#   SKIP_INGEST=1            # Only analyze, don't ingest
#   OLLAMA_MODEL=qwen3.5:397b-cloud  # Change model
#   DRY_RUN=1                # Simulate without API calls
set -euo pipefail

OUT_BASE="/home/user/ingesta"
LOG_DIR="$OUT_BASE/logs"
PID_FILE="$LOG_DIR/vllm_pipeline.pid"
LATEST_LOG_LINK="$LOG_DIR/vllm_pipeline_latest.log"

ACTION="${1:-start}"

start_job() {
  mkdir -p "$LOG_DIR"

  if [[ -f "$PID_FILE" ]]; then
    old_pid="$(cat "$PID_FILE" || true)"
    if [[ -n "${old_pid:-}" ]] && kill -0 "$old_pid" 2>/dev/null; then
      echo "Ya hay un pipeline VLLM corriendo con PID $old_pid"
      echo "Log: $(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || echo 'N/A')"
      echo ""
      echo "Para monitorear: bash $0 tail"
      echo "Para detener:    bash $0 stop"
      exit 1
    fi
    rm -f "$PID_FILE"
  fi

  ts="$(date +%Y%m%d_%H%M%S)"
  run_log="$LOG_DIR/vllm_pipeline_nohup_${ts}.log"

  # Pass environment overrides into the background process
  local env_max_docs="${MAX_VLLM_DOCS:-0}"
  local env_skip_ingest="${SKIP_INGEST:-0}"
  local env_model="${OLLAMA_MODEL:-}"
  local env_dry_run="${DRY_RUN:-0}"
  local env_select_pages="${VLLM_SELECT_PAGES:-auto}"
  local env_max_pages="${VLLM_MAX_PAGES_PER_DOC:-30}"
  local env_dpi="${VLLM_DPI:-200}"
  local env_retry_count="${VLLM_RETRY_COUNT:-5}"
  local env_retry_delay="${VLLM_RETRY_DELAY:-15.0}"
  local env_list_file="${LIST_FILE:-}"

  # Write a temporary launcher script (avoids complex quoting in nohup)
  local launcher="$LOG_DIR/vllm_launcher_${ts}.sh"
  cat > "$launcher" <<LAUNCHER_EOF
#!/usr/bin/env bash
set -euo pipefail
export OUT_BASE="/home/user/ingesta"
export MAX_VLLM_DOCS="${env_max_docs}"
export SKIP_INGEST="${env_skip_ingest}"
export OLLAMA_MODEL="${env_model}"
export DRY_RUN="${env_dry_run}"
export VLLM_SELECT_PAGES="${env_select_pages}"
export VLLM_MAX_PAGES_PER_DOC="${env_max_pages}"
export VLLM_DPI="${env_dpi}"
export VLLM_RETRY_COUNT="${env_retry_count}"
export VLLM_RETRY_DELAY="${env_retry_delay}"
export LIST_FILE="${env_list_file}"

echo '================================================================'
echo ' VLLM Pipeline (nohup background)'
echo " Inicio: \$(date -Is)"
echo ' Config:'
echo "   LIST_FILE=\${LIST_FILE:-<default>}"
echo "   MAX_VLLM_DOCS=\$MAX_VLLM_DOCS"
echo "   SKIP_INGEST=\$SKIP_INGEST"
echo "   OLLAMA_MODEL=\${OLLAMA_MODEL:-<from .env>}"
echo "   DRY_RUN=\$DRY_RUN"
echo "   VLLM_SELECT_PAGES=\$VLLM_SELECT_PAGES"
echo "   VLLM_MAX_PAGES_PER_DOC=\$VLLM_MAX_PAGES_PER_DOC"
echo '================================================================'
echo ''

bash /home/user/ingesta/scripts/run_vllm_pipeline.sh

echo ''
echo '================================================================'
echo " Fin: \$(date -Is)"
echo '================================================================'
LAUNCHER_EOF
  chmod +x "$launcher"

  nohup setsid bash "$launcher" >"$run_log" 2>&1 < /dev/null &

  pid="$!"
  echo "$pid" > "$PID_FILE"

  # Wait briefly for run_vllm_pipeline.sh to create its own log, then link to it
  sleep 2
  local real_log
  real_log="$(ls -t "$LOG_DIR"/vllm_pipeline_[0-9]*.log 2>/dev/null | head -1 || true)"
  if [[ -n "$real_log" ]]; then
    ln -sfn "$real_log" "$LATEST_LOG_LINK"
  else
    ln -sfn "$run_log" "$LATEST_LOG_LINK"
  fi

  echo "================================================================"
  echo " Pipeline VLLM lanzado en background"
  echo "================================================================"
  echo ""
  echo "  PID:    $pid"
  echo "  Log:    $run_log"
  echo ""
  echo "  Monitorear:  bash $0 tail"
  echo "  Estado:      bash $0 status"
  echo "  Detener:     bash $0 stop"
  echo ""
  echo "  Puedes desconectarte. El proceso seguira ejecutandose."
  echo "================================================================"
}

status_job() {
  if [[ ! -f "$PID_FILE" ]]; then
    echo "No hay pipeline VLLM en ejecucion (sin PID file)."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    exit 1
  fi

  # Prefer the real pipeline log (without "nohup" in name) over the wrapper log
  log_file="$(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || true)"
  if [[ -z "$log_file" || ! -s "$log_file" || "$log_file" == *nohup* ]]; then
    local real_log
    real_log="$(ls -t "$LOG_DIR"/vllm_pipeline_[0-9]*.log 2>/dev/null | head -1 || true)"
    if [[ -n "$real_log" && -s "$real_log" ]]; then
      log_file="$real_log"
      ln -sfn "$real_log" "$LATEST_LOG_LINK"
    fi
  fi
  log_file="${log_file:-N/A}"

  if kill -0 "$pid" 2>/dev/null; then
    echo "Pipeline VLLM EN EJECUCION"
    echo "  PID: $pid"
    echo "  Log: $log_file"
    echo ""
    ps -fp "$pid" 2>/dev/null || true
    echo ""
    echo "Ultimas 10 lineas del log:"
    echo "---"
    tail -10 "$log_file" 2>/dev/null || echo "(no disponible)"
    echo "---"
  else
    echo "Pipeline VLLM TERMINADO (PID $pid ya no activo)"
    echo "  Log: $log_file"
    echo ""
    echo "Ultimas 15 lineas del log:"
    echo "---"
    tail -15 "$log_file" 2>/dev/null || echo "(no disponible)"
    echo "---"
    rm -f "$PID_FILE"
  fi
}

stop_job() {
  if [[ ! -f "$PID_FILE" ]]; then
    echo "No hay pipeline VLLM en ejecucion."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    rm -f "$PID_FILE"
    exit 1
  fi

  if kill -0 "$pid" 2>/dev/null; then
    echo "Deteniendo pipeline VLLM (PID $pid)..."
    kill "$pid"
    sleep 3
    if kill -0 "$pid" 2>/dev/null; then
      echo "SIGTERM no funciono, enviando SIGKILL..."
      kill -9 "$pid" || true
      sleep 1
    fi
    echo "Pipeline detenido."
  else
    echo "PID $pid ya no estaba activo."
  fi

  rm -f "$PID_FILE"
}

tail_job() {
  log_file="$(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || true)"
  # Prefer the real pipeline log over the nohup wrapper log
  if [[ -z "$log_file" || ! -s "$log_file" || "$log_file" == *nohup* ]]; then
    local real_log
    real_log="$(ls -t "$LOG_DIR"/vllm_pipeline_[0-9]*.log 2>/dev/null | head -1 || true)"
    if [[ -n "$real_log" && -s "$real_log" ]]; then
      log_file="$real_log"
      ln -sfn "$real_log" "$LATEST_LOG_LINK"
    fi
  fi
  if [[ -z "$log_file" || ! -f "$log_file" ]]; then
    echo "No se encontro log activo."
    echo "Verifica con: bash $0 status"
    exit 1
  fi

  echo "Siguiendo log: $log_file"
  echo "(Ctrl+C para dejar de seguir - el proceso sigue corriendo)"
  echo "---"
  tail -f "$log_file"
}

case "$ACTION" in
  start)  start_job ;;
  status) status_job ;;
  stop)   stop_job ;;
  tail)   tail_job ;;
  *)
    echo "Uso: $0 {start|status|stop|tail}"
    echo ""
    echo "  start   - Lanzar pipeline VLLM en background"
    echo "  status  - Ver si esta corriendo + ultimas lineas del log"
    echo "  stop    - Detener el pipeline"
    echo "  tail    - Seguir el log en tiempo real (Ctrl+C para salir)"
    echo ""
    echo "Variables de entorno opcionales:"
    echo "  MAX_VLLM_DOCS=5              Limitar documentos (prueba)"
    echo "  SKIP_INGEST=1                Solo analizar, no ingestar"
    echo "  OLLAMA_MODEL=qwen3.5:397b-cloud  Cambiar modelo"
    echo "  DRY_RUN=1                    Simular sin llamar API"
    exit 1
    ;;
esac
