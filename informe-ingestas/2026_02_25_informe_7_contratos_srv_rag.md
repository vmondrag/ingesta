# Informe de Ingesta VLLM - 7 Contratos `/srv/rag/F-DATA/`

**Fecha:** 2026-02-25
**Estado:** EN EJECUCION (Fase 4 - Interpretacion VLLM)
**PID:** 59630 (launcher) → 59633 (pipeline)

---

## 1. Resumen Ejecutivo

Se lanzo el pipeline VLLM para procesar 7 contratos ubicados en `/srv/rag/F-DATA/Contratos VT/`. El pipeline escaneo 3,325 PDFs, identifico 236 candidatos con contenido visual de alto valor, y esta ejecutando la interpretacion con el modelo `qwen3-vl:235b-cloud` via Ollama Cloud.

**Tiempo estimado total:** 23-27 horas (basado en promedio de 5.8 min/doc del run anterior).

---

## 2. Origen de los Datos

### 2.1 Archivo lista de directorios (fuente)

**Archivo:** `/home/user/ingesta/LISTA_INGESTA_SRV_RAG.md`

```
/srv/rag/F-DATA/Contratos VT/023_2009_CV_INVEMAR
/srv/rag/F-DATA/Contratos VT/BLOQUE_MORICHE
/srv/rag/F-DATA/Contratos VT/BLOQUE_PUT_6
/srv/rag/F-DATA/Contratos VT/ORGANIZADO_144_2014_CT_ANH_COSLIMH2014
/srv/rag/F-DATA/Contratos VT/ORGANIZADO_225_2015_CT_ANH_GEOPROCESADOS
/srv/rag/F-DATA/Contratos VT/ORGANIZADO_646_2023_CT_ANH_UTINFORSEIS
/srv/rag/F-DATA/Contratos VT/SOL-3227
```

### 2.2 Estructura de metadata

Cada directorio contiene archivos `*.metadata.json` que apuntan a los PDFs originales en `/mnt/RepositorioGG/Contratos VT/` a traves del campo `storageLocation`.

### 2.3 Volumen por contrato

| Contrato | Directorio | PDFs | Critical | High | Vision |
|----------|-----------|------|----------|------|--------|
| 023_2009 | 023_2009_CV_INVEMAR | 3 | 0 | 3 | 3 |
| BLOQUE_MORICHE | BLOQUE_MORICHE | 2 | 0 | 0 | 0 |
| BLOQUE_PUT_6 | BLOQUE_PUT_6 | 1 | 0 | 0 | 0 |
| 144_2014 | ORGANIZADO_144_2014_CT_ANH_COSLIMH2014 | 2,420 | 101 | 1,979 | 161 |
| 225_2015 | ORGANIZADO_225_2015_CT_ANH_GEOPROCESADOS | 62 | 8 | 3 | 9 |
| 646_2023 | ORGANIZADO_646_2023_CT_ANH_UTINFORSEIS | 833 | 118 | 166 | 99 |
| SOL_3227 | SOL-3227 | 4 | 0 | 1 | 0 |
| **TOTAL** | | **3,325** | **227** | **2,152** | **236** |

**Metadata total:** 168,002 archivos `*.metadata.json`

---

## 3. Configuracion del Pipeline

### 3.1 Variables de entorno

| Variable | Valor | Descripcion |
|----------|-------|-------------|
| `LIST_FILE` | `/home/user/ingesta/LISTA_INGESTA_SRV_RAG.md` | Lista de directorios a procesar |
| `MAX_VLLM_DOCS` | `0` (sin limite) | Procesar todos los candidatos |
| `SKIP_INGEST` | `0` | Ingestar al NIM RAG |
| `DRY_RUN` | `0` | Ejecucion real |
| `VLLM_DPI` | `200` | Resolucion de conversion PDF→imagen |
| `VLLM_SELECT_PAGES` | `auto` | Seleccion automatica de paginas |
| `VLLM_MAX_PAGES_PER_DOC` | `30` | Maximo paginas por documento |
| `MIN_VALUE_SCORE` | `4` | Score minimo de valor informacional |
| `VISION_THRESHOLD` | `5` | Umbral de score visual |

### 3.2 Modelo y API

| Parametro | Valor |
|-----------|-------|
| **Modelo** | `qwen3-vl:235b-cloud` |
| **Base URL** | `https://ollama.com/v1` (Ollama Cloud, OpenAI-compatible) |
| **Ingestor NIM RAG** | `http://localhost:8082/v1` |
| **Coleccion Milvus** | `docs_visual_interpretation` |
| **Temperatura** | `0.1` |
| **Max tokens** | `4,096` |

### 3.3 Archivo de configuracion

**ENV file:** `/home/user/ingesta/.env`

---

## 4. Comando de Ejecucion

### 4.1 Comando utilizado para lanzar el pipeline

```bash
LIST_FILE=/home/user/ingesta/LISTA_INGESTA_SRV_RAG.md \
MAX_VLLM_DOCS=0 \
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start
```

### 4.2 Comandos de monitoreo

```bash
# Ver estado y ultimas lineas del log
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh status

# Seguir el log en tiempo real (Ctrl+C para salir)
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh tail

# Detener el pipeline
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh stop

# Ver log detallado directamente
tail -50 /home/user/ingesta/logs/vllm_pipeline_20260225_014224.log
```

### 4.3 Intentos previos

| # | Fecha | Comando | MAX_VLLM_DOCS | Resultado |
|---|-------|---------|---------------|-----------|
| 1 | 2026-02-24 17:25 | `nohup_vllm_pipeline.sh start` | 5 | PermissionError en `analysis_vllm/` (propiedad root) |
| 2 | 2026-02-25 01:27 | `nohup_vllm_pipeline.sh start` | 5 | 5 docs OK, pero crash al guardar summary (permisos) |
| 3 | 2026-02-25 01:42 | `nohup_vllm_pipeline.sh start` | **0** | **EN EJECUCION** (permisos corregidos) |

**Fix de permisos aplicado antes del intento 3:**
```bash
chown -R user:user /home/user/ingesta/analysis_vllm/
```

---

## 5. Proceso (PID) y Archivos de Log

### 5.1 Proceso

| Atributo | Valor |
|----------|-------|
| **PID launcher** | `59630` (bash, setsid/nohup) |
| **PID pipeline** | `59633` (hijo de 59630) |
| **PPID** | `1` (independiente de terminal) |
| **Usuario** | `user` |
| **Inicio** | `2026-02-25 01:42:24 UTC` |

### 5.2 Archivos de log

| Archivo | Descripcion |
|---------|-------------|
| `/home/user/ingesta/logs/vllm_pipeline_20260225_014224.log` | **Log principal** con todo el detalle de ejecucion |
| `/home/user/ingesta/logs/vllm_pipeline_nohup_20260225_014224.log` | Log del wrapper nohup (solo header de config) |
| `/home/user/ingesta/logs/vllm_launcher_20260225_014224.sh` | Script launcher generado automaticamente |
| `/home/user/ingesta/logs/vllm_pipeline_latest.log` | Symlink al log principal activo |

### 5.3 Archivos generados por fase

| Fase | Archivo de salida |
|------|-------------------|
| Fase 1 | `logs/vllm_clasificacion_20260225_014224.json` |
| Fase 2 | `logs/key_pdfs_by_contract_20260225_014228.csv` |
| Fase 2 | `logs/vision_candidates_prioritized_20260225_014228.csv` (236 docs) |
| Fase 2 | `logs/vision_candidates_paths_20260225_014228.txt` |
| Fase 2 | `logs/rag_training_priority_20260225_014228.json` |
| Fase 3 | `logs/vllm_vision_required_20260225_012744.json` |
| Fase 3 | `logs/vllm_vision_required_20260225_012744.csv` |
| Fase 4 | `analysis_vllm/{contract_id}/*.json` (interpretaciones) |
| Fase 4 | `analysis_vllm/vllm_run_summary_*.json` |
| Fase 5 | `staging/docs_visual_interpretation/*.txt` |
| Fase 6 | `logs/vllm_ingest_results_*.csv` |

---

## 6. Fases del Pipeline

El pipeline ejecuta 6 fases secuenciales:

| Fase | Script | Funcion | Estado |
|------|--------|---------|--------|
| 1 | `classify_contracts.py` | Clasifica contratos por dominio y tier | Completada (01:42:24) |
| 2 | `find_key_pdfs.py` | Escanea metadata, prioriza PDFs, identifica candidatos vision | Completada (01:42:28) |
| 3 | `detect_vision_required.py` | Detecta docs que requieren vision en el manifest existente | Completada (01:42:34) |
| 4 | `interpret_with_ollama_vllm.py` | Interpreta PDFs con modelo VLM (imagen→texto estructurado) | **EN EJECUCION** (01:43:23) |
| 5 | `prepare_visual_interpretation_manifest.py` | Normaliza interpretaciones a manifest para ingesta | Pendiente |
| 6 | `ingest_from_manifest.py` | Ingesta documentos al NIM RAG via API | Pendiente |

---

## 7. Flujo Tecnico: Como se Envian los PDFs al Modelo

**El pipeline envia IMAGENES al modelo, no texto.** El modelo `qwen3-vl:235b-cloud` es un Vision Language Model (VLM) que "ve" las paginas como imagenes y extrae informacion estructurada.

### 7.1 Flujo de datos

```
PDF original (en /mnt/RepositorioGG/...)
  │
  ▼
PyMuPDF (fitz) renderiza cada pagina a imagen PNG a 200 DPI
  │
  ▼
Pillow redimensiona si excede MAX_IMAGE_DIMENSION
  │
  ▼
Se codifica la imagen en base64
  │
  ▼
Se envia al modelo qwen3-vl:235b-cloud via API OpenAI-compatible
  (https://ollama.com/v1/chat/completions)
  │
  ▼
El modelo VLM "lee" la imagen y responde con JSON estructurado
  (entidades geologicas, hechos, valores numericos, figuras)
  │
  ▼
Se guarda la interpretacion en analysis_vllm/{contrato}/*.json
  │
  ▼
Se normaliza a texto plano en staging/docs_visual_interpretation/*.txt
  │
  ▼
Se ingesta al NIM RAG (Milvus collection: docs_visual_interpretation)
```

### 7.2 Paso a paso detallado

**Paso 1 - Seleccion de paginas** (`interpret_with_ollama_vllm.py`)
- El pipeline abre el PDF con PyMuPDF
- Analiza el texto de cada pagina buscando keywords geocientificos
- Selecciona automaticamente hasta 30 paginas mas relevantes (`VLLM_SELECT_PAGES=auto`)
- Prioriza paginas con mapas, figuras sismicas, registros de pozo, tablas de datos

**Paso 2 - Renderizado a imagen** (`render_pdf_page()`, linea 292)
- Cada pagina seleccionada se renderiza como imagen PNG
- Resolucion: 200 DPI (`VLLM_DPI=200`)
- Formula: `zoom = dpi / 72.0` → factor 2.78x sobre resolucion base
- Si la imagen excede el limite de dimension, se redimensiona con Pillow (LANCZOS)

**Paso 3 - Codificacion base64**
- La imagen PNG se codifica en base64 ASCII
- Esto permite enviarla inline en el JSON del request HTTP

**Paso 4 - Envio al modelo VLM** (`call_ollama_vision()`, linea 447)
- Se construye un mensaje con dos partes:
  - `text`: Prompt en español pidiendo extraer informacion tecnica geocientifica
  - `image_url`: La imagen de la pagina como `data:image/png;base64,...`
- Se envia via POST a `https://ollama.com/v1/chat/completions`
- Parametros: `temperature=0.1`, `max_tokens=4096`, `response_format=json_object`
- El modelo tiene un system prompt especializado en geociencias (linea 78)

**Paso 5 - Respuesta del modelo**
- El modelo VLM analiza visualmente la imagen
- Devuelve un JSON estructurado con:
  - `summary`: Resumen de la pagina
  - `entities`: Entidades geocientificas (formaciones, pozos, cuencas, minerales)
  - `facts`: Hechos extraidos
  - `numeric_values`: Valores con unidades (profundidad, porosidad, coordenadas)
  - `figure_description`: Descripcion de figuras/mapas si los hay
  - `confidence`: Nivel de confianza (0.0 - 1.0)

**Paso 6 - Almacenamiento**
- Las interpretaciones de todas las paginas se agregan en un JSON por documento
- Se guarda en `analysis_vllm/{contract_id}/{nombre_pdf}_qwen3-vl_235b-cloud_{timestamp}.json`
- Al final se genera un `vllm_run_summary_*.json` con estadisticas globales

**Paso 7 - Normalizacion** (Fase 5)
- `prepare_visual_interpretation_manifest.py` convierte los JSON en texto plano
- Genera archivos `.txt` en `staging/docs_visual_interpretation/`
- Aplica chunking: `VISUAL_CHUNK_SIZE=700`, `VISUAL_CHUNK_OVERLAP=120`

**Paso 8 - Ingesta al NIM RAG** (Fase 6)
- `ingest_from_manifest.py` envia cada chunk al ingestor NIM en `http://localhost:8082/v1`
- Se almacena en la coleccion Milvus `docs_visual_interpretation`
- Resultados en `logs/vllm_ingest_results_*.csv`

### 7.3 Por que imagenes y no texto?

Los documentos geocientificos de ANH contienen informacion que un extractor de texto convencional **no puede interpretar**:

- **Mapas geologicos** con capas, colores, leyendas y simbolos
- **Secciones sismicas** con horizontes interpretados y fallas
- **Registros de pozo** (well logs) con multiples curvas graficas
- **Figuras y diagramas** tecnicos (crossplots, columnas estratigraficas)
- **Tablas escaneadas** que no son texto seleccionable
- **PDFs escaneados** donde todo el contenido es imagen

El modelo VLM puede "ver" estos elementos visuales y describirlos en texto estructurado, lo cual es imposible con OCR o extraccion de texto tradicional.

---

## 8. Avance Actual (al momento de generar este informe)

| Metrica | Valor |
|---------|-------|
| **Documento actual** | 28/236 (~12%) |
| **Interpretaciones guardadas** | 21 (10 de 646_2023, 11 de 144_2014) |
| **Fase actual** | 4 - Interpretacion VLLM |
| **Doc en proceso** | INFORME_FINAL_FUERTE NORTE 3D-2007.pdf (pagina 15/30) |

### 8.1 Interpretaciones guardadas por contrato

| Contrato | Interpretaciones | Directorio |
|----------|-----------------|------------|
| 144_2014 | 11 | `analysis_vllm/144_2014/` |
| 646_2023 | 10 | `analysis_vllm/646_2023/` |

---

## 9. Contexto: Run Anterior (referencia)

Para comparacion, el primer run del pipeline proceso contratos de `/mnt/FDATA/F-DATA-PDF/`:

| Metrica | Run 1 (2026-02-20) | Run actual (2026-02-25) |
|---------|---------------------|------------------------|
| **Lista** | `LISTA_INGESTA_DIRECTORIOS.md` | `LISTA_INGESTA_SRV_RAG.md` |
| **Base path** | `/mnt/FDATA/F-DATA-PDF/` | `/srv/rag/F-DATA/Contratos VT/` |
| **Contratos** | 18 | 7 |
| **PDFs escaneados** | ~576 | 3,325 |
| **Candidatos vision** | 64 | 236 |
| **Docs procesados** | 64 | 236 (en progreso) |
| **Paginas interpretadas** | 354 | ~est. 3,000-5,000 |
| **Duracion** | 6.2 horas | ~23-27 horas (estimado) |
| **Docs ingestados** | 323 exitosos, 1 error | Pendiente |

---

## 10. Arquitectura de Scripts

```
nohup_vllm_pipeline.sh          # Wrapper: lanza en background, maneja start/stop/status/tail
  └── run_vllm_pipeline.sh       # Orquestador: ejecuta las 6 fases en secuencia
        ├── classify_contracts.py         # Fase 1: clasificacion
        ├── find_key_pdfs.py              # Fase 2: identificacion y priorizacion
        ├── detect_vision_required.py     # Fase 3: deteccion vision en manifest
        ├── interpret_with_ollama_vllm.py # Fase 4: interpretacion VLM
        ├── prepare_visual_interpretation_manifest.py  # Fase 5: normalizacion
        └── ingest_from_manifest.py       # Fase 6: ingesta a NIM RAG
```

**Directorio base:** `/home/user/ingesta/`
**Scripts:** `/home/user/ingesta/scripts/`

---

## 11. Problemas Resueltos

### 11.1 PermissionError en `analysis_vllm/`

**Problema:** El directorio `/home/user/ingesta/analysis_vllm/` tenia propiedad `root:root` por un run anterior ejecutado como root. Los runs como `user` no podian escribir.

**Solucion:** `chown -R user:user /home/user/ingesta/analysis_vllm/`

### 11.2 nohup_vllm_pipeline.sh no pasaba LIST_FILE

**Problema:** El wrapper nohup no exportaba la variable `LIST_FILE` al proceso background, por lo que siempre usaba la lista default.

**Solucion:** Se agrego `local env_list_file="${LIST_FILE:-}"` y `export LIST_FILE="${env_list_file}"` al launcher.

### 11.3 status/tail mostraban log incorrecto

**Problema:** `status` y `tail` apuntaban al log del wrapper nohup (solo header), no al log real del pipeline con el progreso detallado.

**Solucion:** Se modifico `status_job()` y `tail_job()` para detectar y preferir el log real `vllm_pipeline_[0-9]*.log` sobre el log nohup.

---

## 12. Proximos Pasos

1. **Monitorear** el pipeline hasta que complete los 236 documentos (~23-27 horas desde inicio)
2. **Verificar** el summary en `analysis_vllm/vllm_run_summary_*.json` al finalizar
3. **Revisar** resultados de ingesta en `logs/vllm_ingest_results_*.csv`
4. **Evaluar** calidad de interpretaciones antes de procesar mas contratos
5. **Considerar** ingesta de contratos pendientes de `/mnt/FDATA/F-DATA-PDF/` (una vez la metadata este disponible)
