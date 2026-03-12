# Manual de Usuario - Ingesta RAG (GIS + LAS + Contenido de Documentos)

## 1) Objetivo

Este manual describe como preparar e ingerir:
- Metadata GIS (`.md` de carpetas GIS)
- Metadata de well logs LAS (`*_metadata.md`)
- Contenido documental preprocesado (`*.content.md`, proveniente de PDF/Word/Excel/etc)

al pipeline RAG (ingestor + vector DB) usando scripts en `/home/user/ingesta/scripts`.

Recomendacion operativa:
- Usar modo `compact` por defecto.
- Activar JSON completo (`full`) solo para analisis tecnicos puntuales.

## 2) Salidas

El proceso crea:
- Staging: `/home/user/ingesta/staging`
- Manifiestos: `/home/user/ingesta/manifests`
- Logs de ejecucion: `/home/user/ingesta/logs`

Colecciones objetivo:
- `gis_metadata`
- `well_logs`
- `docs_content`
- `docs_visual_interpretation` (opcional, para analisis de imagenes OPUS/GPT)

## 3) Prerrequisitos

1. Servicios RAG arriba:
```bash
bash /home/user/rag_ops/remote/05a-verify-services.sh
```

2. Python 3 + `requests`.

3. Si usas backend/frontend local:
- `ALLOWED_DIRECTORIES` debe incluir `/home/user/ingesta`
- `.md` ya habilitado en `app-ingesta-frontend/backend/src/config.ts`

## 4) Scripts

- `/home/user/ingesta/scripts/generate_staging.py`
  - Genera staging y manifiestos.
- `/home/user/ingesta/scripts/generate_staging.sh`
  - Wrapper con base del contrato 035_2008.
- `/home/user/ingesta/scripts/ingest_from_manifest.py`
  - Ingesta por manifiesto CSV.
- `/home/user/ingesta/scripts/run_ingesta_recomendada.sh`
  - Ingesta de metadata (`gis_metadata` + `well_logs`).
- `/home/user/ingesta/scripts/run_ingesta_contenido_total.sh`
  - Ingesta completa (`gis_metadata` + `well_logs` + `docs_content`).
- `/home/user/ingesta/scripts/nohup_ingesta_total.sh`
  - Lanzador en background con `start|status|stop` (usa `setsid + nohup`).
- `/home/user/ingesta/scripts/detect_vision_required.py`
  - Detecta PDFs `vision_required` en `docs_content_manifest.csv` con score explicable.
- `/home/user/ingesta/scripts/prepare_visual_interpretation_manifest.py`
  - Convierte salidas JSON de OPUS/GPT a staging+manifest para `docs_visual_interpretation`.
- `/home/user/ingesta/scripts/run_ingesta_visual_collection.sh`
  - Ingesta de la coleccion `docs_visual_interpretation`.
- `/home/user/ingesta/scripts/consulta_nim_avanzadas_035.py`
  - Ejecuta 20 preguntas avanzadas para el contrato 035/2008 y calcula scoring automatico.
- `/home/user/ingesta/scripts/run_preguntas_nim_avanzadas_035.sh`
  - Wrapper para ejecutar el set avanzado.

## 5) Modos de staging

1. `compact` (default)
- GIS/LAS: recorta bloques JSON extensos.
- `docs_content`: mantiene contenido textual del `.content.md`.

2. `full`
- GIS/LAS: conserva JSON completo.
- `docs_content`: mismo contenido del `.content.md`.

3. dual (`--emit-both`)
- Genera `*_compact.txt` y `*_full.txt`.
- Genera manifiestos por variante.

## 6) Parametros - generate_staging.py

Ayuda:
```bash
python3 /home/user/ingesta/scripts/generate_staging.py --help
```

Parametros:
- `--base`: ruta origen a escanear.
- `--out-base`: raiz de salida (`staging`, `manifests`, `logs`).
- `--dry-run`: no escribe archivos.
- `--include-json`: modo `full`.
- `--emit-both`: genera `compact` y `full`.

Ejemplos:
```bash
# Recomendado (compact)
/home/user/ingesta/scripts/generate_staging.sh

# Full
/home/user/ingesta/scripts/generate_staging.sh --include-json

# Compact + Full
/home/user/ingesta/scripts/generate_staging.sh --emit-both

# Simulacion
/home/user/ingesta/scripts/generate_staging.sh --dry-run
```

Manifiestos generados (modo simple):
- `/home/user/ingesta/manifests/gis_metadata_manifest.csv`
- `/home/user/ingesta/manifests/well_logs_manifest.csv`
- `/home/user/ingesta/manifests/docs_content_manifest.csv`

Manifiestos generados (dual):
- `.../gis_metadata_manifest_compact.csv`
- `.../gis_metadata_manifest_full.csv`
- `.../well_logs_manifest_compact.csv`
- `.../well_logs_manifest_full.csv`
- `.../docs_content_manifest_compact.csv`
- `.../docs_content_manifest_full.csv`

## 7) Parametros - ingest_from_manifest.py

Ayuda:
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py --help
```

Obligatorios:
- `--manifest`
- `--collection`

Opcionales:
- `--ingestor-url` (default `http://localhost:8082/v1`)
- `--embedding-dimension` (default `2048`)
- `--chunk-size` (default `512`)
- `--chunk-overlap` (default `80`)
- `--variant` (`compact|full`, default `compact`)
- `--max-files` (default `0` = todos)
- `--start-index` (reanudar)
- `--poll-interval`
- `--timeout-per-file`
- `--results-file` (ruta fija log)
- `--dry-run`

## 8) Flujo recomendado (con contenido de documentos)

1. Verificar servicios:
```bash
bash /home/user/rag_ops/remote/05a-verify-services.sh
```

2. Generar staging y manifiestos (`compact`):
```bash
/home/user/ingesta/scripts/generate_staging.sh
```

3. Piloto corto por coleccion:
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/gis_metadata_manifest.csv \
  --collection gis_metadata \
  --variant compact \
  --max-files 10

python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/well_logs_manifest.csv \
  --collection well_logs \
  --variant compact \
  --max-files 20

python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_content_manifest.csv \
  --collection docs_content \
  --variant compact \
  --max-files 20
```

4. Ingesta completa con contenido total:
```bash
/home/user/ingesta/scripts/run_ingesta_contenido_total.sh
```

5. Ingesta completa en segundo plano (`nohup`):
```bash
/home/user/ingesta/scripts/nohup_ingesta_total.sh start
/home/user/ingesta/scripts/nohup_ingesta_total.sh status
/home/user/ingesta/scripts/nohup_ingesta_total.sh stop
```

6. Pruebas avanzadas NIM (20 preguntas + scoring):
```bash
/home/user/ingesta/scripts/run_preguntas_nim_avanzadas_035.sh
```

7. Generar matriz markdown sin consultar RAG:
```bash
python3 /home/user/ingesta/scripts/consulta_nim_avanzadas_035.py \
  --dry-run \
  --matrix-md-out /home/user/ingesta/questions/nim_capacidades_avanzadas_20_035_matriz.md
```

## 9) Ejemplos utiles

Solo contenido documental (`*.content.md`):
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_content_manifest.csv \
  --collection docs_content \
  --variant compact
```

Reanudar docs desde indice 2000:
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_content_manifest.csv \
  --collection docs_content \
  --variant compact \
  --start-index 2000
```

Ajustar chunking para contenido largo:
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_content_manifest.csv \
  --collection docs_content \
  --variant compact \
  --chunk-size 700 \
  --chunk-overlap 120
```

Forzar log de salida:
```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_content_manifest.csv \
  --collection docs_content \
  --variant compact \
  --results-file /home/user/ingesta/logs/docs_lote1.csv
```

## 10) Validacion

Revision rapida:
```bash
head -n 5 /home/user/ingesta/manifests/gis_metadata_manifest.csv
head -n 5 /home/user/ingesta/manifests/well_logs_manifest.csv
head -n 5 /home/user/ingesta/manifests/docs_content_manifest.csv
ls -lh /home/user/ingesta/logs
```

Estados en logs:
- Exito: `SUCCESS`, `SUCCEEDED`, `COMPLETED`, `DONE`, `FINISHED`
- Error: `FAILED`, `ERROR`, `TIMEOUT`, `MISSING`

## 10.1 Pipeline visual avanzado (OPUS/GPT -> NIM RAG)

1. Detectar candidatos visuales por contrato:
```bash
python3 /home/user/ingesta/scripts/detect_vision_required.py \
  --manifest /home/user/ingesta/manifests/060_2005/docs_content_manifest.csv \
  --threshold 5 \
  --pages-threshold 40 \
  --chars-per-page-threshold 1200 \
  --output-json /home/user/ingesta/logs/060_2005_vision_required.json \
  --output-csv /home/user/ingesta/logs/060_2005_vision_required.csv \
  --output-required-list /home/user/ingesta/logs/060_2005_vision_required.txt
```

2. Ejecutar OPUS 4.6 o GPT 5.2 fuera de este script y guardar resultados JSON en un directorio.
Formato recomendado por archivo:
```json
{
  "contract_id": "060_2005",
  "contract": "ORGANIZADO_060_2005_CT_ANH_BGPCOL",
  "domain": "seismic_acquisition",
  "source_path": "/mnt/FDATA/F-DATA-PDF/.../INFORME_FINAL.pdf",
  "provider": "opus-4.6",
  "generated_at": "2026-02-20T03:00:00Z",
  "pages": [
    {
      "page": 128,
      "figure_id": "Figura 23",
      "summary": "Interpretacion geofisica de ...",
      "extracted_facts": ["..."],
      "numeric_values": [{"name": "fold", "value": 180, "unit": "-"}],
      "geoscience_entities": ["Fm Iro", "Atrato-San Juan"],
      "confidence": 0.82
    }
  ]
}
```

3. Preparar staging+manifest de `docs_visual_interpretation`:
```bash
python3 /home/user/ingesta/scripts/prepare_visual_interpretation_manifest.py \
  --analysis-dir /home/user/ingesta/vision_outputs \
  --analysis-pattern '*.json' \
  --docs-content-manifest /home/user/ingesta/manifests/060_2005/docs_content_manifest.csv \
  --per-contract-layout
```

4. Ingestar la coleccion visual:
```bash
MANIFEST=/home/user/ingesta/manifests/060_2005/docs_visual_interpretation_manifest.csv \
COLLECTION=docs_visual_interpretation \
/home/user/ingesta/scripts/run_ingesta_visual_collection.sh
```

5. Opcional en `run_piloto.sh`:
- `ENABLE_VISION_DETECTOR=1`: ejecuta detector por contrato.
- `EMIT_VISION_PLACEHOLDERS=1`: genera placeholders (solo para pruebas).
- `ENABLE_VISION_INGEST=1`: ingesta placeholders al terminar staging.

## 11) Troubleshooting

1. `ingestor-server` no responde
```bash
curl -s -o /dev/null -w '%{http_code}\n' 'http://localhost:8082/v1/health?check_dependencies=true'
```

2. Timeouts frecuentes
- Bajar `--max-files`
- Subir `--timeout-per-file` (ej. `1200`)
- Revisar carga de servicios NIM/Milvus

3. `MISSING staged file`
- Regenerar staging:
```bash
/home/user/ingesta/scripts/generate_staging.sh
```

4. Respuestas pobres en RAG
- Confirmar `variant=compact`
- Probar chunking mas amplio para `docs_content`
- Usar `full` solo si necesitas citas exactas de campos JSON

## 12) Recomendacion final

Para operacion estable:
1. `compact`
2. piloto corto
3. ingesta completa
4. revisar logs y reintentar fallidos por lote
