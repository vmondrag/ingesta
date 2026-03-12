#!/usr/bin/env bash
# nohup_vllm_pipeline_run3.sh - Launch Run 3 pipeline in background
#
# Run 3: 15 contratos pendientes apuntando a /mnt/RepositorioGG/Contratos VT/
#
# Usage:
#   bash ingesta/scripts/nohup_vllm_pipeline_run3.sh start
#   bash ingesta/scripts/nohup_vllm_pipeline_run3.sh status
#   bash ingesta/scripts/nohup_vllm_pipeline_run3.sh stop
#   bash ingesta/scripts/nohup_vllm_pipeline_run3.sh tail
#
# Environment overrides (optional):
#   MAX_VLLM_DOCS=5          # Limit docs for testing
#   SKIP_INGEST=1            # Only analyze, don't ingest
#   DRY_RUN=1                # Simulate without API calls
set -euo pipefail

OUT_BASE="/home/user/ingesta"
LOG_DIR="$OUT_BASE/logs"
PID_FILE="$LOG_DIR/vllm_pipeline_run3.pid"
LATEST_LOG_LINK="$LOG_DIR/vllm_pipeline_run3_latest.log"

ACTION="${1:-start}"

start_job() {
  mkdir -p "$LOG_DIR"

  if [[ -f "$PID_FILE" ]]; then
    old_pid="$(cat "$PID_FILE" || true)"
    if [[ -n "${old_pid:-}" ]] && kill -0 "$old_pid" 2>/dev/null; then
      echo "Ya hay un pipeline Run 3 corriendo con PID $old_pid"
      echo "Log: $(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || echo 'N/A')"
      echo ""
      echo "Para monitorear: bash $0 tail"
      echo "Para detener:    bash $0 stop"
      exit 1
    fi
    rm -f "$PID_FILE"
  fi

  ts="$(date +%Y%m%d_%H%M%S)"
  run_log="$LOG_DIR/vllm_pipeline_run3_nohup_${ts}.log"

  local env_max_docs="${MAX_VLLM_DOCS:-0}"
  local env_skip_ingest="${SKIP_INGEST:-0}"
  local env_dry_run="${DRY_RUN:-0}"
  local env_select_pages="${VLLM_SELECT_PAGES:-auto}"
  local env_max_pages="${VLLM_MAX_PAGES_PER_DOC:-30}"
  local env_dpi="${VLLM_DPI:-200}"
  local env_retry_count="${VLLM_RETRY_COUNT:-5}"
  local env_retry_delay="${VLLM_RETRY_DELAY:-15.0}"

  local launcher="$LOG_DIR/vllm_launcher_run3_${ts}.sh"
  cat > "$launcher" <<LAUNCHER_EOF
#!/usr/bin/env bash
set -euo pipefail
export OUT_BASE="/home/user/ingesta"
export LIST_FILE="/home/user/ingesta/LISTA_INGESTA_RUN3.md"
export MAX_VLLM_DOCS="${env_max_docs}"
export SKIP_INGEST="${env_skip_ingest}"
export DRY_RUN="${env_dry_run}"
export VLLM_SELECT_PAGES="${env_select_pages}"
export VLLM_MAX_PAGES_PER_DOC="${env_max_pages}"
export VLLM_DPI="${env_dpi}"
export VLLM_RETRY_COUNT="${env_retry_count}"
export VLLM_RETRY_DELAY="${env_retry_delay}"

echo '================================================================'
echo ' VLLM Pipeline RUN 3 (nohup background)'
echo " Inicio: \$(date -Is)"
echo ' 15 contratos pendientes - /mnt/RepositorioGG/Contratos VT/'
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

  sleep 2
  local real_log
  real_log="$(ls -t "$LOG_DIR"/vllm_pipeline_[0-9]*.log 2>/dev/null | head -1 || true)"
  if [[ -n "$real_log" ]]; then
    ln -sfn "$real_log" "$LATEST_LOG_LINK"
  else
    ln -sfn "$run_log" "$LATEST_LOG_LINK"
  fi

  echo "================================================================"
  echo " Pipeline VLLM Run 3 lanzado en background"
  echo "================================================================"
  echo ""
  echo "  PID:    $pid"
  echo "  Log:    $run_log"
  echo "  Lista:  /home/user/ingesta/LISTA_INGESTA_RUN3.md"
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
    echo "No hay pipeline Run 3 en ejecucion (sin PID file)."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    exit 1
  fi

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
    echo "Pipeline Run 3 EN EJECUCION"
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
    echo "Pipeline Run 3 TERMINADO (PID $pid ya no activo)"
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
    echo "No hay pipeline Run 3 en ejecucion."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    rm -f "$PID_FILE"
    exit 1
  fi

  if kill -0 "$pid" 2>/dev/null; then
    echo "Deteniendo pipeline Run 3 (PID $pid)..."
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

  echo "Siguiendo log Run 3: $log_file"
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
    echo "  start   - Lanzar pipeline Run 3 en background"
    echo "  status  - Ver si esta corriendo + ultimas lineas del log"
    echo "  stop    - Detener el pipeline"
    echo "  tail    - Seguir el log en tiempo real (Ctrl+C para salir)"
    echo ""
    echo "Variables de entorno opcionales:"
    echo "  MAX_VLLM_DOCS=5       Limitar documentos (prueba)"
    echo "  SKIP_INGEST=1         Solo analizar, no ingestar"
    echo "  DRY_RUN=1             Simular sin llamar API"
    exit 1
    ;;
esac
