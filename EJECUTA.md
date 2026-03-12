
Script nohup total: nohup_ingesta_total.sh
Comandos: start | status | stop
Flujo: healthcheck -> generate_staging (compact por defecto) -> ingesta de gis_metadata, well_logs, docs_content
Usa setsid + nohup para que el proceso quede desacoplado.

/home/user/ingesta/scripts/nohup_ingesta_total.sh status
tail -f /home/user/ingesta/logs/ingesta_total_20260214_221440.log



STOP: /home/user/ingesta/scripts/nohup_ingesta_total.sh stop


Deteccion visual avanzada por contrato (ejemplo):
python3 /home/user/ingesta/scripts/detect_vision_required.py \
  --manifest /home/user/ingesta/manifests/060_2005/docs_content_manifest.csv \
  --output-json /home/user/ingesta/logs/060_2005_vision_required.json \
  --output-csv /home/user/ingesta/logs/060_2005_vision_required.csv

Preparar coleccion visual desde salidas OPUS/GPT:
python3 /home/user/ingesta/scripts/prepare_visual_interpretation_manifest.py \
  --analysis-dir /home/user/ingesta/vision_outputs \
  --per-contract-layout

Ingestar docs_visual_interpretation:
MANIFEST=/home/user/ingesta/manifests/060_2005/docs_visual_interpretation_manifest.csv \
/home/user/ingesta/scripts/run_ingesta_visual_collection.sh
