#!/usr/bin/env bash
set -euo pipefail

OUT_BASE="/home/user/ingesta"
LOG_DIR="$OUT_BASE/logs"
PID_FILE="$LOG_DIR/ingesta_total.pid"
LATEST_LOG_LINK="$LOG_DIR/ingesta_total_latest.log"

ACTION="${1:-start}"

start_job() {
  mkdir -p "$LOG_DIR"

  if [[ -f "$PID_FILE" ]]; then
    old_pid="$(cat "$PID_FILE" || true)"
    if [[ -n "${old_pid:-}" ]] && kill -0 "$old_pid" 2>/dev/null; then
      echo "Ya hay una ingesta corriendo con PID $old_pid"
      echo "Log: $(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || echo 'N/A')"
      exit 1
    fi
    rm -f "$PID_FILE"
  fi

  ts="$(date +%Y%m%d_%H%M%S)"
  run_log="$LOG_DIR/ingesta_total_${ts}.log"

  # Use setsid + nohup so the process survives the launcher shell lifecycle.
  setsid nohup bash -lc '
    set -euo pipefail
    export OUT_BASE="/home/user/ingesta"
    export INGESTOR_URL="${INGESTOR_URL:-http://localhost:8082/v1}"
    export EMBEDDING_DIMENSION="${EMBEDDING_DIMENSION:-2048}"
    export CHUNK_SIZE="${CHUNK_SIZE:-512}"
    export CHUNK_OVERLAP="${CHUNK_OVERLAP:-80}"
    export VARIANT="${VARIANT:-compact}"

    echo "[$(date -Is)] Inicio ingesta total (nohup)"
    echo "[$(date -Is)] Config: INGESTOR_URL=$INGESTOR_URL VARIANT=$VARIANT CHUNK_SIZE=$CHUNK_SIZE CHUNK_OVERLAP=$CHUNK_OVERLAP"

    bash /home/user/rag_ops/remote/05a-verify-services.sh || true

    echo "[$(date -Is)] Paso 1/2: Generar staging ($VARIANT)"
    if [[ "$VARIANT" == "full" ]]; then
      /home/user/ingesta/scripts/generate_staging.sh --include-json
    else
      /home/user/ingesta/scripts/generate_staging.sh
    fi

    echo "[$(date -Is)] Paso 2/2: Ingesta colecciones (gis_metadata, well_logs, docs_content)"
    /home/user/ingesta/scripts/run_ingesta_contenido_total.sh

    echo "[$(date -Is)] Ingesta total finalizada"
  ' >"$run_log" 2>&1 < /dev/null &

  pid="$!"
  echo "$pid" > "$PID_FILE"
  ln -sfn "$run_log" "$LATEST_LOG_LINK"

  echo "Ingesta lanzada en background"
  echo "PID: $pid"
  echo "Log: $run_log"
  echo "Para monitorear: tail -f $run_log"
}

status_job() {
  if [[ ! -f "$PID_FILE" ]]; then
    echo "No existe PID file. No hay ingesta en ejecucion."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    exit 1
  fi

  if kill -0 "$pid" 2>/dev/null; then
    echo "Ingesta en ejecucion. PID: $pid"
    echo "Log: $(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || echo 'N/A')"
    ps -fp "$pid" || true
  else
    echo "PID $pid no esta activo."
    echo "Ultimo log: $(readlink -f "$LATEST_LOG_LINK" 2>/dev/null || echo 'N/A')"
    exit 1
  fi
}

stop_job() {
  if [[ ! -f "$PID_FILE" ]]; then
    echo "No existe PID file."
    exit 1
  fi

  pid="$(cat "$PID_FILE" || true)"
  if [[ -z "${pid:-}" ]]; then
    echo "PID file vacio."
    exit 1
  fi

  if kill -0 "$pid" 2>/dev/null; then
    kill "$pid"
    sleep 2
    if kill -0 "$pid" 2>/dev/null; then
      echo "Proceso no termino con SIGTERM, enviando SIGKILL..."
      kill -9 "$pid" || true
    fi
    echo "Ingesta detenida. PID: $pid"
  else
    echo "PID $pid no estaba activo."
  fi

  rm -f "$PID_FILE"
}

case "$ACTION" in
  start) start_job ;;
  status) status_job ;;
  stop) stop_job ;;
  *)
    echo "Uso: $0 {start|status|stop}"
    exit 1
    ;;
esac
