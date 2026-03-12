# Estrategia de Ingesta con Modelos VLLM en Ollama Cloud para NIM RAG

Fecha: 2026-02-19
Actualizado: 2026-02-20
Autor: CODEX

## 0. Alcance y contexto

Este documento extiende la estrategia definida en:
- `ingesta/2026_02_19_Estrategia_Ingesta_CODEX.md` (estrategia base)
- `ingesta/Documentos/2026_02_18_PLAN_INGESTA_AVANZADO.md` (plan de 3 capas)

Incorpora modelos VLLM (Vision Large Language Models) desplegados en Ollama Cloud
como alternativa y complemento a OPUS 4.6 / GPT 5.2 para la capa de
enriquecimiento visual (Fase D del pipeline).

Rutas objetivo:
- Fuente contractual: `/mnt/RepositorioGG/Contratos VT/`
- Fuente procesada: `/mnt/FDATA/F-DATA-PDF/`
- Directorios a procesar: `ingesta/LISTA_INGESTA_DIRECTORIOS.md` (18 contratos)
- Credenciales: `ingesta/.env`

## 1. Modelos VLLM evaluados en Ollama Cloud

### 1.1 Modelos confirmados con capacidad vision

| Modelo | Tag Ollama | Vision | OCR | Contexto | Params Activos | Costo |
|--------|-----------|--------|-----|----------|----------------|-------|
| **Qwen3-VL** | `qwen3-vl:235b-cloud` | Nativo | 32 idiomas | 256K-1M | 22B (MoE) | Ollama Pro/Max |
| **Qwen3.5** | `qwen3.5:397b-cloud` | Nativo | Excelente | 262K-1M | 17B (MoE) | Ollama Pro/Max |
| **Kimi-K2.5** | `kimi-k2.5:cloud` | Nativo | 92.3% OCRBench | 256K | Completo | Ollama Pro/Max |

### 1.2 Modelo descartado

| Modelo | Tag Ollama | Razon de exclusion |
|--------|-----------|-------------------|
| **GLM-5** | `glm-5:cloud` | Solo texto. NO soporta imagenes. |

Para OCR en familia GLM usar **GLM-OCR** (0.9B, local, #1 en OmniDocBench 94.62%).

### 1.3 Modelos locales complementarios

| Modelo | Params | Fortaleza | Uso recomendado |
|--------|--------|-----------|-----------------|
| GLM-OCR | 0.9B | #1 OCR mundial | Pre-procesamiento masivo local |
| Granite3.2-Vision | Compacto | Tablas y graficos | Documentos tecnicos estructurados |
| MiniCPM-V 2.6 | ~8B | 1.8M pixels | PDFs escaneados |
| Qwen3-VL:8b | 8B | Vision general local | Pruebas y desarrollo |

### 1.4 Asignacion de modelos por tipo de documento

| Tipo de documento | Modelo recomendado | Razon |
|-------------------|-------------------|-------|
| Informes finales con figuras/mapas | `qwen3-vl:235b-cloud` | #1 en procesamiento de imagenes (48% market share) |
| Documentos largos >100 paginas | `qwen3.5:397b-cloud` | Mayor contexto efectivo, 17B activos |
| Analisis contractual multi-paso | `kimi-k2.5:cloud` | Capacidades agenticas nativas |
| OCR masivo pre-procesamiento | GLM-OCR (local) | 0.9B, gratuito, 1.86 pags/seg |
| Tablas y datos estructurados | Granite3.2-Vision (local) | Optimizado para tablas/graficos |

## 2. Arquitectura de pipeline VLLM integrada

### 2.1 Diagrama de flujo

```
LISTA_INGESTA_DIRECTORIOS.md (18 contratos)
         │
         ▼
┌─────────────────────────────────────────────────────┐
│  FASE 1: IDENTIFICACION (find_key_pdfs.py)          │
│                                                      │
│  Escaneo de PDFs por contrato                        │
│  Score de valor informacional                        │
│  Score de complejidad visual                         │
│  Ranking priorizado por contrato                     │
│                                                      │
│  Output:                                             │
│  - key_pdfs_by_contract.csv                          │
│  - vision_candidates_prioritized.csv                 │
│  - rag_training_priority.json                        │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  FASE 2: DETECCION (detect_vision_required.py)      │
│                                                      │
│  Scoring visual + scoring informacional              │
│  Seleccion de candidatos vision_required=true        │
│  Heuristicas: ext, keywords, paginas, densidad OCR  │
│  + NUEVO: informational_value_score                  │
│                                                      │
│  Output:                                             │
│  - vision_required_report.json/csv                   │
│  - docs_visual_interpretation placeholders           │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  FASE 3: INTERPRETACION VLLM                        │
│  (interpret_with_ollama_vllm.py)                    │
│                                                      │
│  API: Ollama Cloud (OpenAI-compatible)               │
│  Endpoint: https://ollama.com/v1                     │
│  Auth: Bearer token desde .env                       │
│                                                      │
│  Para cada PDF vision_required + alto valor:         │
│  1. Render paginas candidatas a imagen (200 DPI)     │
│  2. Seleccion inteligente de paginas (auto/sampled)  │
│  3. Envio a VLLM con prompt geocientifico            │
│  4. Parse respuesta JSON estructurada                │
│  5. Guardar resultado por contrato                   │
│                                                      │
│  Output: analysis_vllm/{contract_id}/*.json          │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  FASE 4: NORMALIZACION                              │
│  (prepare_visual_interpretation_manifest.py)         │
│                                                      │
│  Convierte JSON del VLLM a formato canonico          │
│  Genera staging + manifest para ingesta              │
│  Compatible con provider: qwen3-vl, qwen3.5, kimi   │
│                                                      │
│  Output:                                             │
│  - staging/docs_visual_interpretation/*.visual.txt   │
│  - manifests/docs_visual_interpretation_manifest.csv │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  FASE 5: INGESTA NIM RAG                            │
│  (ingest_from_manifest.py)                          │
│                                                      │
│  Servidor: http://localhost:8082/v1                   │
│  Embedding: 2048 dimensiones                         │
│  Chunk: 700/120 (visual)                             │
│  Custom metadata: contract_id, domain, contract_name │
│                                                      │
│  Colecciones:                                        │
│  - docs_content (texto base)                         │
│  - docs_visual_interpretation (VLLM)                 │
│  - gis_metadata                                      │
│  - well_logs                                         │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│  FASE 6: EVALUACION A/B                             │
│                                                      │
│  A0: NIM RAG baseline (sin vision)                   │
│  A1: NIM + metadata optimizada                       │
│  A5: NIM + vision Qwen3-VL:235b                     │
│  A6: NIM + vision Qwen3.5:397b                      │
│  A7: NIM + vision Kimi-K2.5                          │
│  A8: NIM + OCR GLM-OCR + Qwen3-VL (hibrido)        │
│                                                      │
│  Metricas: ExpertScore, VisionDelta, Groundedness    │
└─────────────────────────────────────────────────────┘
```

### 2.2 Configuracion de acceso (ingesta/.env)

```env
# Ollama Cloud (OpenAI-compatible)
OLLAMA_BASE_URL=https://ollama.com/v1
OLLAMA_API_KEY=<key>
OLLAMA_MODEL=qwen3-vl:235b-cloud

# Modelos alternativos
OLLAMA_MODEL_LONG_DOCS=qwen3.5:397b-cloud
OLLAMA_MODEL_AGENTIC=kimi-k2.5:cloud

# NIM RAG local
INGESTOR_URL=http://localhost:8082/v1
EMBEDDING_DIMENSION=2048
```

## 3. Contratos objetivo (LISTA_INGESTA_DIRECTORIOS.md)

Los 18 directorios a procesar con su clasificacion esperada:

| # | Directorio | Contract ID | Dominio esperado |
|---|-----------|------------|-----------------|
| 1 | ORGANIZADO_463_2021_CT_ANH_UPTC | 463_2021 | geological_mapping |
| 2 | ORGANIZADO_BASE_DE_DATOS_ASSET_DB_2013 | ASSET_DB_2013 | generic |
| 3 | ORGANIZADO_314_2015_CT_ANH_UTINTERV | 314_2015 | generic |
| 4 | ORGANIZADO_074_2005_CT_ANH_CARSON | 074_2005 | onshore_geophysics |
| 5 | ORGANIZADO_169_2012_CT_ANH_COGS | 169_2012 | geological_mapping |
| 6 | GIS | GIS | generic |
| 7 | CBM | CBM | well_drilling |
| 8 | ORGANIZADO_315_2012_CT_ANH_SUNGEMINI | 315_2012 | generic |
| 9 | ORGANIZADO_2062057_2006_CTD_FONADE_... | 2062057_2006 | generic |
| 10 | ORGANIZADO_014_2010_CVI_ANH_EAFIT | 014_2010 | generic |
| 11 | ORGANIZADO_2072122_2007_CTD_FONADE_G2SEISMIC_... | 2072122_2007 | seismic_acquisition |
| 12 | ORGANIZADO_431_2020_CTI_ANH_UCALDAS | 431_2020 | geological_mapping |
| 13 | ORGANIZADO_097_2005_CT_ANH_UTKPITALGEO | 097_2005 | geological_mapping |
| 14 | ORGANIZADO_2101705_2010_CTD_FONADE_TMG_... | 2101705_2010 | generic |
| 15 | MULTICLIENTE_ABANICO_MAGDALENA | MULTICLIENTE | seismic_acquisition |
| 16 | ORGANIZADO_058_2013_CVM_ANH_ECOPETROL | 058_2013 | generic |
| 17 | ORGANIZADO_203_2012_CT_ANH_UTEXPLORASUR | 203_2012 | geological_mapping |
| 18 | ORGANIZADO_236_2021_CVID_ANH_SGC_428_2020_... | 236_2021 | generic |

## 4. Scripts implementados

### 4.1 Nuevos scripts VLLM

#### `scripts/find_key_pdfs.py`
**Proposito:** Identificar PDFs de alto valor informacional por contrato.

**Scoring de valor informacional:**
- `+5` Keywords de alto valor (informe_final, informe_tecnico, estudio, resultado)
- `+3` Keywords de valor medio (informe, reporte, documento)
- `+5` Directorio INF/ o Informes/
- `+4` Directorio TR/ o Trabajos/
- `-3` Keywords administrativos (acta, factura, poliza, certificado)
- `+2` Documento largo (>40 paginas)
- `+1` Metadata con descripcion tecnica rica
- `+1` Archivo grande (>10MB, indica contenido denso)

**Tiers de prioridad:**
- `critical` (score >= 8): Informes finales, estudios clave
- `high` (score >= 5): Informes tecnicos con figuras
- `medium` (score >= 3): Documentos de soporte tecnico
- `low` (score < 3): Administrativos, legales, duplicados

**Uso:**
```bash
python3 ingesta/scripts/find_key_pdfs.py \
  --list-file ingesta/LISTA_INGESTA_DIRECTORIOS.md \
  --top-n 20 \
  --min-value-score 4
```

**Salidas:**
- `logs/key_pdfs_by_contract_<ts>.csv` - Ranking completo
- `logs/vision_candidates_prioritized_<ts>.csv` - Candidatos VLLM priorizados
- `logs/rag_training_priority_<ts>.json` - Top documentos para RAG
- `logs/vision_candidates_paths_<ts>.txt` - Lista de rutas para pipeline

#### `scripts/interpret_with_ollama_vllm.py`
**Proposito:** Interpretar paginas PDF con modelos VLLM via Ollama Cloud API.

**Flujo:**
1. Lee lista de PDFs (texto o CSV)
2. Carga credenciales desde `.env`
3. Para cada PDF:
   - Selecciona paginas candidatas (estrategia configurable)
   - Renderiza paginas a imagen PNG (200 DPI default)
   - Envia a Ollama Cloud API (OpenAI-compatible)
   - Parsea respuesta JSON estructurada
   - Guarda resultado por contrato

**Estrategias de seleccion de paginas:**
- `auto`: Heuristica por keywords (figura, tabla, mapa) + deteccion de imagenes
- `all`: Todas las paginas
- `first_last`: Primera, ultima y central
- `sampled`: Cada N paginas

**Uso:**
```bash
# Con modelo por defecto (.env)
python3 ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list ingesta/logs/vision_candidates_paths_<ts>.txt \
  --output-dir ingesta/analysis_vllm \
  --select-pages auto \
  --max-pages-per-doc 30

# Con modelo especifico
python3 ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list ingesta/logs/vision_candidates_paths_<ts>.txt \
  --model qwen3.5:397b-cloud \
  --output-dir ingesta/analysis_vllm

# Dry run para verificar seleccion de paginas
python3 ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list ingesta/logs/vision_candidates_paths_<ts>.txt \
  --dry-run --verbose
```

**Formato de salida (compatible con prepare_visual_interpretation_manifest.py):**
```json
{
  "contract_id": "060_2005",
  "contract": "ORGANIZADO_060_2005_CT_ANH_BGPCOL",
  "domain": "seismic_acquisition",
  "source_path": "/mnt/FDATA/...",
  "provider": "qwen3-vl:235b-cloud",
  "generated_at": "2026-02-20T03:00:00Z",
  "pages": [
    {
      "page": 128,
      "figure_id": "Figura 23",
      "summary": "Interpretacion geofisica...",
      "extracted_facts": ["..."],
      "numeric_values": [{"name": "fold", "value": 180, "unit": "-"}],
      "geoscience_entities": ["Fm Iro", "Atrato-San Juan"],
      "confidence": 0.82
    }
  ]
}
```

### 4.2 Scripts existentes actualizados

#### `scripts/detect_vision_required.py` (actualizado)
**Cambios:**
- Nuevo campo `informational_value_score` en el reporte
- Scoring de valor informacional integrado (keywords, directorio, metadata)
- Campo `priority_tier` (critical/high/medium/low)
- Campo `combined_score` = vision_score + informational_value
- Nuevo parametro `--enable-value-scoring`
- Referencia al placeholder ahora indica VLLM como opcion ademas de OPUS/GPT

#### `scripts/run_vllm_pipeline.sh` (nuevo)
**Proposito:** Orquestacion end-to-end del pipeline VLLM.

**Fases:**
1. Clasificacion de contratos
2. Identificacion de PDFs clave (find_key_pdfs.py)
3. Deteccion de documentos visuales (detect_vision_required.py)
4. Interpretacion VLLM (interpret_with_ollama_vllm.py)
5. Normalizacion (prepare_visual_interpretation_manifest.py)
6. Ingesta a NIM RAG (ingest_from_manifest.py)

**Uso:**
```bash
# Pipeline completo
bash ingesta/scripts/run_vllm_pipeline.sh

# Solo fases de analisis (sin ingesta)
SKIP_INGEST=1 bash ingesta/scripts/run_vllm_pipeline.sh

# Dry run
DRY_RUN=1 bash ingesta/scripts/run_vllm_pipeline.sh

# Con modelo especifico
OLLAMA_MODEL=qwen3.5:397b-cloud bash ingesta/scripts/run_vllm_pipeline.sh

# Limitar documentos para prueba
MAX_VLLM_DOCS=5 bash ingesta/scripts/run_vllm_pipeline.sh
```

## 5. Plan de implementacion por fases

### Fase 1: Preparacion (Dia 1-2)

**Objetivo:** Inventario completo y priorizacion.

**Pasos:**
1. Ejecutar `classify_contracts.py` sobre los 18 directorios
2. Ejecutar `find_key_pdfs.py` para ranking de valor
3. Validar acceso a Ollama Cloud API (test con 1 pagina)
4. Instalar dependencias: `pip install pymupdf Pillow requests`

**Comandos:**
```bash
# Clasificar contratos
python3 ingesta/scripts/classify_contracts.py \
  --list-file ingesta/LISTA_INGESTA_DIRECTORIOS.md \
  --print-summary

# Identificar PDFs clave
python3 ingesta/scripts/find_key_pdfs.py \
  --list-file ingesta/LISTA_INGESTA_DIRECTORIOS.md \
  --top-n 20

# Test de conectividad Ollama Cloud
python3 ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list <primer_pdf_de_prueba> \
  --max-docs 1 --max-pages-per-doc 2 --verbose
```

**Entregable:** `rag_training_priority.json` con ranking global.

### Fase 2: Ingesta base textual (Dia 3-5)

**Objetivo:** Ingestar los 18 contratos en colecciones base.

**Pasos:**
1. Generar staging para los 18 contratos
2. Detectar documentos vision-required
3. Ingestar `docs_content`, `gis_metadata`, `well_logs`

**Comandos:**
```bash
# Pipeline base completo
bash ingesta/scripts/run_piloto.sh \
  --enable-custom-metadata \
  ENABLE_VISION_DETECTOR=1

# O ingesta total
bash ingesta/scripts/run_ingesta_contenido_total.sh
```

**Entregable:** 3 colecciones base pobladas en NIM RAG.

### Fase 3: Interpretacion VLLM (Dia 6-10)

**Objetivo:** Procesar PDFs de alto valor con modelos VLLM.

**Pasos:**
1. Filtrar vision candidates con valor >= 4
2. Ejecutar `interpret_with_ollama_vllm.py` con `qwen3-vl:235b-cloud`
3. Normalizar salida con `prepare_visual_interpretation_manifest.py`
4. Ingestar `docs_visual_interpretation`

**Comandos:**
```bash
# Pipeline VLLM completo
bash ingesta/scripts/run_vllm_pipeline.sh

# O paso a paso:
# 1. Interpretar
python3 ingesta/scripts/interpret_with_ollama_vllm.py \
  --input-list ingesta/logs/vision_candidates_paths_<ts>.txt \
  --output-dir ingesta/analysis_vllm \
  --select-pages auto \
  --max-pages-per-doc 30

# 2. Normalizar
python3 ingesta/scripts/prepare_visual_interpretation_manifest.py \
  --analysis-dir ingesta/analysis_vllm \
  --docs-content-manifest ingesta/manifests/docs_content_manifest.csv \
  --provider-default "qwen3-vl:235b-cloud"

# 3. Ingestar
python3 ingesta/scripts/ingest_from_manifest.py \
  --manifest ingesta/manifests/docs_visual_interpretation_manifest.csv \
  --collection docs_visual_interpretation \
  --chunk-size 700 --chunk-overlap 120 \
  --enable-custom-metadata
```

**Entregable:** Coleccion `docs_visual_interpretation` poblada.

### Fase 4: Evaluacion A/B (Dia 11-14)

**Objetivo:** Medir impacto real del enriquecimiento VLLM.

**Variantes a evaluar:**
| Variante | Descripcion |
|---------|-------------|
| A0 | NIM RAG sin vision (baseline) |
| A5 | NIM + Qwen3-VL:235b vision |
| A6 | NIM + Qwen3.5:397b vision |
| A7 | NIM + Kimi-K2.5 vision |
| A8 | NIM + GLM-OCR + Qwen3-VL (hibrido) |

**Metricas objetivo (Gate 1 - Piloto):**
- `ExpertScore global >= 80%`
- `VisionDelta >= +8 puntos` en preguntas visuales
- `CitationPrecision@contract >= 85%`
- `CrossContractLeakage <= 15%`

### Fase 5: Optimizacion y batch (Dia 15-20)

**Objetivo:** Escalar a todos los contratos.

**Pasos:**
1. Seleccionar mejor modelo (A5/A6/A7) por metricas
2. Procesar contratos restantes con modelo ganador
3. Re-evaluar con banco de preguntas extendido
4. Documentar resultados y decidir Go/No-Go a Gate 2

## 6. Busqueda de PDFs clave por contrato

### 6.1 Criterio de prioridad

La busqueda de PDFs clave se basa en un scoring compuesto que combina:

**Valor informacional (que aporta al RAG):**
- Tipo de documento: Informes finales > Informes tecnicos > Estudios > Documentos generales
- Posicion en arbol: INF/ > TR/ > DOC/ > ADMIN/
- Riqueza de metadata: descripcion tecnica, keywords geociencificos
- Tamanio y profundidad: documentos largos y densos son mas valiosos

**Complejidad visual (que necesita VLLM):**
- PDFs escaneados (sin texto extraible)
- Baja densidad de texto por pagina
- Keywords visuales en ruta (figura, mapa, seccion)
- Alto numero de paginas

### 6.2 Flujo de priorizacion por contrato

```
Para cada contrato en LISTA_INGESTA_DIRECTORIOS.md:
│
├── 1. CRITICOS (tier=critical, info_value >= 8)
│   ├── Informes Finales de Exploración
│   ├── Informes Ejecutivos con mapas/figuras
│   └── → Ingestar completo + Vision VLLM (todas las paginas clave)
│
├── 2. ALTO VALOR (tier=high, info_value >= 5)
│   ├── Informes Técnicos con figuras
│   ├── Estudios geológicos/geofísicos
│   └── → Ingestar completo + Vision selectiva (auto strategy)
│
├── 3. VALOR MEDIO (tier=medium, info_value >= 3)
│   ├── Documentos de soporte técnico
│   ├── Anexos con datos
│   └── → Ingestar texto + Vision solo si vision_score >= 5
│
└── 4. BAJO VALOR (tier=low, info_value < 3)
    ├── Administrativos, legales, correspondencia
    └── → Solo metadata ligera, sin vision
```

## 7. Costos estimados

### 7.1 Ollama Cloud pricing

| Plan | Precio | Uso estimado |
|------|--------|-------------|
| Pro | $20/mes | Fase de pruebas (5-10 docs/dia) |
| Max | $100/mes | Fase de produccion (50+ docs/dia) |

### 7.2 Comparacion con OPUS 4.6 / GPT 5.2

| Aspecto | OPUS/GPT | Ollama Cloud VLLM |
|---------|----------|-------------------|
| Costo mensual estimado | $500-2000+ | $20-100 |
| API unificada | 2 APIs | 1 API |
| Privacidad datos | Cloud terceros | Ollama Cloud |
| Calidad OCR imagenes | Excelente | Excelente (Qwen3-VL #1) |
| Integracion NIM | Via API | Kimi-K2.5 nativo en NIM |

### 7.3 Estimacion para 18 contratos

Suponiendo ~50 PDFs vision-required, ~30 paginas clave por PDF:
- Total paginas: ~1,500
- Tokens estimados: ~3M tokens (entrada) + ~1.5M (salida)
- Costo Ollama Max: $100/mes (flat rate)
- Costo OPUS equivalente: ~$300-600 (por tokens)

## 8. Riesgos y mitigacion

| Riesgo | Impacto | Mitigacion |
|--------|---------|-----------|
| Rate limits Ollama Cloud | Retrasos en batch | Retry con backoff, procesamiento nocturno |
| Calidad inferior a OPUS en casos especificos | Score < esperado | Evaluacion A/B, fallback a OPUS para casos criticos |
| PyMuPDF no extrae bien paginas escaneadas | Imagenes de baja calidad | Ajustar DPI, usar GLM-OCR como preprocesamiento |
| JSON mal formado en respuesta VLLM | Perdida de datos | Parser con fallback a texto plano, retry |
| Cambios en API Ollama Cloud | Pipeline roto | Versionado de API, tests de conectividad |
| Exceso de paginas enviadas (costo tokens) | Sobrecosto | Estrategia auto con limites, cache por checksum |

## 9. Dependencias tecnicas

### 9.1 Python
```
requests>=2.28
pymupdf>=1.23  (para render PDF a imagen)
Pillow>=9.0    (para resize de imagenes)
```

### 9.2 Infraestructura existente
- NIM RAG: `http://localhost:8082/v1` (ingestor-server)
- Milvus: `localhost:19530` (vector store)
- LLM NIM: `localhost:8999` (Llama-3.3-Nemotron-Super-49b)
- PaddleOCR: `localhost:8009` (OCR base)

### 9.3 Ollama Cloud
- Endpoint: `https://ollama.com/v1`
- Auth: Bearer token
- Formato: OpenAI-compatible (chat/completions)
- Modelos: qwen3-vl:235b-cloud, qwen3.5:397b-cloud, kimi-k2.5:cloud

## 10. Entregables del plan

| # | Entregable | Estado | Script |
|---|-----------|--------|--------|
| 1 | Documento de estrategia VLLM | Completado | Este archivo |
| 2 | Script find_key_pdfs.py | Completado | `scripts/find_key_pdfs.py` |
| 3 | Script interpret_with_ollama_vllm.py | Completado | `scripts/interpret_with_ollama_vllm.py` |
| 4 | Script run_vllm_pipeline.sh | Completado | `scripts/run_vllm_pipeline.sh` |
| 5 | Actualizacion detect_vision_required.py | Completado | `scripts/detect_vision_required.py` |
| 6 | Actualizacion .env | Completado | `ingesta/.env` |
| 7 | Evaluacion A/B VLLM | Pendiente | Fase 4 del plan |
| 8 | Resultados comparativos | Pendiente | Post evaluacion |

## 11. Recomendacion final

Para los 18 contratos en `LISTA_INGESTA_DIRECTORIOS.md`:

1. **Usar `qwen3-vl:235b-cloud` como modelo VLLM principal** - Mayor track record en procesamiento de imagenes, OCR en 32 idiomas, robusto con documentos degradados.

2. **Usar `qwen3.5:397b-cloud` para documentos >100 paginas** - Mayor contexto efectivo y mejor razonamiento en documentos largos.

3. **Usar `find_key_pdfs.py` para priorizar** - No todos los PDFs merecen analisis profundo. El scoring de valor informacional permite focalizar recursos en documentos que realmente aportan al RAG.

4. **Ejecutar pipeline completo con `run_vllm_pipeline.sh`** - Orquestacion end-to-end que integra identificacion, deteccion, interpretacion, normalizacion e ingesta.

5. **Evaluar con pruebas A/B antes de escalar** - Confirmar que el enriquecimiento VLLM mejora realmente el score experto antes de procesar el corpus completo.
