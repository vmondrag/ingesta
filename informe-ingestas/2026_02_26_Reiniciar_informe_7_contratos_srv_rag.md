# Reiniciar Ingesta VLLM - 7 Contratos `/srv/rag/F-DATA/`
# Guia de Optimizacion de Throughput

**Fecha:** 2026-02-26
**Objetivo:** Cerrar la brecha de velocidad (1.6 docs/hora real vs 5.8 min/doc estimado)
**Contratos pendientes:** 7 contratos en `/srv/rag/F-DATA/Contratos VT/`
**Docs pendientes:** ~178 de 236 vision candidates (24.6% completado)

---

## 1. Diagnostico del Problema

| Metrica | Estimado | Real | Brecha |
|---------|----------|------|--------|
| Velocidad | 5.8 min/doc | 37.5 min/doc | 6.5x mas lento |
| Throughput | ~10 docs/hora | 1.6 docs/hora | -84% |
| Rate limit events | 0 | 24 (HTTP 429) | Throttling activo |
| Proyeccion completar | ~1 dia | ~4.6 dias | +3.6 dias |

**Causa raiz:** Retry insuficiente (2 reintentos, 5s base delay) + procesamiento secuencial (1 doc a la vez) + plan Ollama Cloud Pro con rate limits bajos.

---

## 2. Tres Vectores de Optimizacion

### Vector A: Mejorar Manejo de Rate Limits (Inmediato, sin costo)

El script `interpret_with_ollama_vllm.py` tiene retry con backoff exponencial pero con valores muy conservadores por defecto:

**Valores actuales vs optimizados:**

| Parametro | Default | Optimizado |
|-----------|---------|------------|
| `--retry-count` | 2 | 5 |
| `--retry-delay` | 5.0s | 15.0s |
| Max espera total | ~30s | ~180s |

**Comando SSH:**

```bash
python3 /home/user/ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list /home/user/ingesta/logs/vision_candidates_paths_*.txt \
  --output-dir /home/user/ingesta/analysis_vllm \
  --env-file /home/user/ingesta/.env \
  --retry-count 5 \
  --retry-delay 15.0 \
  --max-pages-per-doc 30 \
  --select-pages auto \
  --verbose
```

**Impacto esperado:** De 1.6 docs/hora a ~2.5 docs/hora (-36% tiempo total).

---

### Vector B: Paralelismo Manual por Contratos (Inmediato, sin costo)

El pipeline actual procesa 1 documento a la vez de forma secuencial. Se puede lanzar multiples instancias, una por contrato.

#### B.1 Paralelismo en VLLM Interpretation (Phase 4)

```bash
# Terminal 1 - Contrato 144_2014
nohup python3 /home/user/ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list /home/user/ingesta/analysis_vllm/144_2014/pending_paths.txt \
  --output-dir /home/user/ingesta/analysis_vllm \
  --env-file /home/user/ingesta/.env \
  --retry-count 5 --retry-delay 15.0 \
  --verbose \
  > /home/user/ingesta/logs/vllm_144_2014.log 2>&1 &

# Terminal 2 - Contrato 646_2023
nohup python3 /home/user/ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list /home/user/ingesta/analysis_vllm/646_2023/pending_paths.txt \
  --output-dir /home/user/ingesta/analysis_vllm \
  --env-file /home/user/ingesta/.env \
  --retry-count 5 --retry-delay 15.0 \
  --verbose \
  > /home/user/ingesta/logs/vllm_646_2023.log 2>&1 &

# Terminal 3 - Contrato 023_2009
nohup python3 /home/user/ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list /home/user/ingesta/analysis_vllm/023_2009/pending_paths.txt \
  --output-dir /home/user/ingesta/analysis_vllm \
  --env-file /home/user/ingesta/.env \
  --retry-count 5 --retry-delay 15.0 \
  --verbose \
  > /home/user/ingesta/logs/vllm_023_2009.log 2>&1 &
```

> **PRECAUCION:** No lanzar mas de 3-4 procesos VLLM simultaneos con Ollama Cloud Pro ($20/mo) — el rate limit bloqueara las peticiones. Con Max ($100/mo) se puede subir a 6-8 workers.

#### B.2 Paralelismo en Ingesta al RAG (Phase 6)

Dividir el manifest en chunks y lanzar en paralelo:

```bash
cd /home/user/ingesta

# Obtener header del CSV
head -1 manifests/docs_content_manifest.csv > /tmp/header.csv

# Dividir sin header en chunks de 100 archivos
tail -n +2 manifests/docs_content_manifest.csv | split -l 100 - /tmp/manifest_chunk_

# Agregar header a cada chunk y lanzar en paralelo
for chunk in /tmp/manifest_chunk_*; do
  cat /tmp/header.csv "$chunk" > "${chunk}_with_header.csv"
  nohup python3 scripts/ingest_from_manifest.py \
    --manifest "${chunk}_with_header.csv" \
    --collection docs_content \
    --ingestor-url http://localhost:8082/v1 \
    --enable-custom-metadata \
    --results-file "logs/ingest_$(basename $chunk).csv" \
    > "logs/ingest_$(basename $chunk).log" 2>&1 &
done
```

**Impacto esperado:** De 1.6 docs/hora a ~5-6 docs/hora con 3 workers (-70% tiempo total).

---

### Vector C: Upgrade a Ollama Cloud Max ($100/mo)

| Metrica | Pro ($20/mo) | Max ($100/mo) |
|---------|-------------|---------------|
| Rate limit | ~10 req/min | ~60 req/min |
| Concurrencia | 1-2 workers | 4-8 workers |
| Velocidad estimada | 1.6 docs/hora | 8-10 docs/hora |
| Completar 236 docs | ~6.1 dias | ~1 dia |

**Procedimiento:**
1. Ir a https://ollama.com y hacer upgrade del plan
2. No se requiere cambiar la API key ni la configuracion en `.env`
3. Los nuevos limites aplican inmediatamente

---

## 3. Ejecucion Recomendada Paso a Paso

### Paso 0: Verificar servicios activos

```bash
bash /home/user/rag_ops/remote/05a-verify-services.sh
```

### Paso 1: Ver estado actual del pipeline

```bash
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh status
```

### Paso 2: Ver cuantos docs faltan por procesar

```bash
# Ver que contratos tienen resultados
ls /home/user/ingesta/analysis_vllm/

# Total de candidatos vision
wc -l /home/user/ingesta/logs/vision_candidates_paths_*.txt
```

### Paso 3: Lanzar pipeline optimizado

```bash
VLLM_SELECT_PAGES=auto \
VLLM_MAX_PAGES_PER_DOC=30 \
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start
```

### Paso 4: Monitorear en tiempo real

```bash
# Seguir log (Ctrl+C para salir sin detener el proceso)
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh tail
```

### Paso 5: Detener si es necesario

```bash
bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh stop
```

### Paso 6: Resumir despues de interrupcion

La ingesta soporta resume con `--start-index`:

```bash
python3 /home/user/ingesta/scripts/ingest_from_manifest.py \
  --manifest /home/user/ingesta/manifests/docs_visual_interpretation_manifest.csv \
  --collection docs_visual_interpretation \
  --start-index 58 \
  --enable-custom-metadata \
  --results-file /home/user/ingesta/logs/resume_results.csv
```

---

## 4. Configuracion Avanzada del Pipeline

### Variables de entorno disponibles para `run_vllm_pipeline.sh`

| Variable | Default | Descripcion |
|----------|---------|-------------|
| `DRY_RUN` | 0 | Modo simulacion (sin llamadas API) |
| `SKIP_FIND_KEY` | 0 | Saltar Phase 2 (find key PDFs) |
| `SKIP_DETECT` | 0 | Saltar Phase 3 (detect vision) |
| `SKIP_INTERPRET` | 0 | Saltar Phase 4 (VLLM) |
| `SKIP_NORMALIZE` | 0 | Saltar Phase 5 (normalizar) |
| `SKIP_INGEST` | 0 | Saltar Phase 6 (ingestar) |
| `VLLM_DPI` | 200 | Calidad de renderizado PDF |
| `VLLM_SELECT_PAGES` | auto | Estrategia: `auto\|all\|first_last\|sampled` |
| `VLLM_MAX_PAGES_PER_DOC` | 30 | Max paginas por documento |
| `VLLM_MAX_TOKENS` | 4096 | Max tokens de salida VLLM |
| `MAX_VLLM_DOCS` | 0 (all) | Limitar total de docs (para pruebas) |
| `MIN_VALUE_SCORE` | 4 | Score minimo informacional |
| `VISION_THRESHOLD` | 5 | Umbral de score de vision |
| `TOP_N` | 20 | Top N documentos por contrato |

### Ejemplos de ejecucion personalizada

```bash
# Solo analisis (sin ingesta)
SKIP_INGEST=1 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Modelo para documentos largos (>100 paginas)
OLLAMA_MODEL=qwen3.5:397b-cloud bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Dry run (sin llamadas API)
DRY_RUN=1 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Todas las paginas (sin sampling)
VLLM_SELECT_PAGES=all bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start

# Prueba con 10 documentos
MAX_VLLM_DOCS=10 bash /home/user/ingesta/scripts/nohup_vllm_pipeline.sh start
```

---

## 5. Resumen de Impacto Esperado

| Optimizacion | Velocidad actual | Velocidad esperada | Reduccion tiempo |
|---|---|---|---|
| Solo retry mejorado (Vector A) | 1.6 docs/h | ~2.5 docs/h | -36% |
| + Paralelismo 3 workers (A+B) | 1.6 docs/h | ~5-6 docs/h | -70% |
| + Upgrade a Max (A+B+C) | 1.6 docs/h | **~8-10 docs/h** | **-84%** |

**Proyeccion para 178 docs pendientes:**

| Escenario | Tiempo estimado |
|-----------|----------------|
| Sin optimizar | ~4.6 dias |
| Vector A solamente | ~3.0 dias |
| Vectores A + B | ~1.4 dias |
| Vectores A + B + C | **~18-22 horas** |

---

## 6. Archivos de Referencia

| Archivo | Proposito |
|---------|-----------|
| `/home/user/ingesta/scripts/run_vllm_pipeline.sh` | Orquestacion principal |
| `/home/user/ingesta/scripts/nohup_vllm_pipeline.sh` | Lanzador background |
| `/home/user/ingesta/scripts/interpret_with_ollama_vllm.py` | Llamadas VLLM |
| `/home/user/ingesta/scripts/ingest_from_manifest.py` | Ingesta a RAG |
| `/home/user/ingesta/.env` | Credenciales y config |
| `/home/user/ingesta/logs/vllm_pipeline_latest.log` | Log activo |
| `/home/user/ingesta/manifests/` | Manifests CSV |
| `/home/user/ingesta/analysis_vllm/` | Resultados VLLM |

---

## 7. Contratos Objetivo

Los 7 contratos de `/srv/rag/F-DATA/Contratos VT/`:

1. `023_2009_CV_INVEMAR`
2. `BLOQUE_MORICHE`
3. `BLOQUE_PUT_6`
4. `144_2014_CT_ANH_COSLIMH2014`
5. `225_2015_CT_ANH_GEOPROCESADOS`
6. `646_2023_CT_ANH_UTINFORSEIS`
7. `SOL-3227`

**Total:** 3,325 PDFs escaneados → 236 vision candidates → 58 procesados (24.6%) → 178 pendientes
