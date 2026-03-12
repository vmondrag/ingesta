# Estado rapido (PID + ultimas lineas)
bash ingesta/scripts/nohup_vllm_pipeline_run3.sh status

# Seguir log en tiempo real (Ctrl+C para salir)
bash ingesta/scripts/nohup_vllm_pipeline_run3.sh tail

# Ver progreso numerico (docs procesados / total)
grep -oP '\[\d+/1274\]' ingesta/logs/vllm_pipeline_20260309_150710.log | tail -1

# Contar paginas interpretadas hasta ahora
grep -c 'Pages interpreted' ingesta/logs/vllm_pipeline_20260309_150710.log

# Contar errores/reintentos
grep -c -iE 'ERROR|retry|failed' ingesta/logs/vllm_pipeline_20260309_150710.log

# Detener si es necesario
bash ingesta/scripts/nohup_vllm_pipeline_run3.sh stop
