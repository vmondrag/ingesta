Lanzar en background (puedes desconectarte despues)

# Pipeline completo (18 contratos)
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start
Si quieres probar primero con pocos documentos

# Solo 3 documentos de prueba
MAX_VLLM_DOCS=3 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Solo analisis sin ingestar a NIM RAG
SKIP_INGEST=1 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Dry-run (sin llamar API, solo ver que haria)
DRY_RUN=1 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start
Cuando te reconectes

# Ver si sigue corriendo + ultimas lineas
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh status

# Seguir el log en tiempo real (Ctrl+C para salir sin detener)
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh tail

# Detener si es necesario
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh stop
El proceso usa setsid + nohup por lo que sobrevive al cierre de la terminal SSH. Los logs quedan en ingesta/logs/vllm_pipeline_nohup_*.log

------------------------------------------ Proceso 18 contratos.
# Log detallado (1,792 líneas):
less /home/user/ingesta/logs/vllm_pipeline_20260220_234334.log

# Resultados de ingesta:
cat /home/user/ingesta/logs/vllm_ingest_results_20260220_234334.csv

# Resumen del run VLLM:
cat /home/user/ingesta/analysis_vllm/vllm_run_summary_20260220_234534.json
