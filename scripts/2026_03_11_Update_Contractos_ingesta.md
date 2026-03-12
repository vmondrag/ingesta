# Update: Soporte de Documentos Contractuales en Pipeline de Ingesta

**Fecha:** 2026-03-11
**Autor:** Claude Code (asistido)
**Referencia:** `ontologia/analisis_modelo_contractual_BIEN_Contratos.md`

---

## 1. Resumen Ejecutivo

Se implementaron modificaciones en **6 scripts Python**, **1 script Bash** y **2 archivos de configuracion** para incorporar la identificacion, clasificacion, interpretacion e ingesta de **documentos contractuales** (administrativos, legales y juridico-tecnicos) al pipeline RAG NIM existente.

Anteriormente, estos documentos (~22,195, el 71.4% del corpus) eran excluidos como "ruido administrativo". Con esta actualizacion, los documentos contractuales de valor se identifican mediante un **sistema de triple scoring** (Informational + Vision + Contract Value) y se procesan en fases paralelas dedicadas (4C/5C/6C) hacia una nueva coleccion Milvus `docs_contractual`.

---

## 2. Archivos Modificados

| Archivo | Tipo | Lineas (antes → despues) |
|---------|------|--------------------------|
| `config/contract_keywords.json` | **NUEVO** | — → 52 |
| `config/domains.json` | Modificado | 35 → 38 |
| `scripts/classify_contracts.py` | Modificado | 324 → 460 |
| `scripts/find_key_pdfs.py` | Modificado | 741 → 940 |
| `scripts/interpret_with_ollama_vllm.py` | Modificado | 765 → 882 |
| `scripts/prepare_visual_interpretation_manifest.py` | Modificado | 467 → 565 |
| `scripts/ingest_from_manifest.py` | Modificado | 330 → 344 |
| `scripts/run_vllm_pipeline.sh` | Modificado | 280 → 401 |

**Total:** 3,592 lineas de codigo en scripts + 52 lineas de configuracion + 38 lineas domains.

---

## 3. Detalle de Cambios por Archivo

### 3.1 `config/contract_keywords.json` (NUEVO)

Archivo central de configuracion para clasificacion contractual. Contiene:

- **`contract_high_keywords`** — 7 terminos de alto valor: minuta, contrato_principal, convenio, acuerdo, objeto_contractual, clausula, obligacion
- **`contract_legal_keywords`** — 9 terminos legales: otrosi, adicion, cesion, prorroga, suspension, terminacion, liquidacion, resolucion, adjudicacion
- **`contract_support_keywords`** — 6 terminos de soporte: acta_inicio, acta_cierre, informe_cumplimiento, informe_ejecucion, balance, seguimiento
- **`contract_low_keywords`** — 7 terminos de bajo valor: factura, recibo, formato_vacio, caratula, indice, tabla_contenido, memorando_interno
- **`adm_subdirectory_map`** — Mapeo de 6 subdirectorios ADM/ a fases del ciclo de vida contractual con bonus de scoring
- **`filename_to_ontology_class`** — 17 patrones regex → clases de ontologia BIEN (Contract, Addendum, Resolution, etc.)
- **`contract_type_prefixes`** — 4 prefijos de tipo de contrato ANH (CT, CTI, CVD, CVM)

### 3.2 `config/domains.json`

Agregada entrada para dominio contractual:

```json
"contractual": {"chunk_size": 600, "chunk_overlap": 100}
```

Chunking mas grande que geocientific (512/80) para preservar contexto de clausulas.

### 3.3 `scripts/classify_contracts.py`

**Nuevas funciones:**

| Funcion | Descripcion |
|---------|-------------|
| `classify_ontology_class(filename_lower)` | Clasifica archivo por nombre usando patrones regex → clase ontologia BIEN |
| `parse_contract_type(contract_name)` | Extrae tipo de contrato (CT/CTI/CVD/CVM) del nombre de carpeta |
| `parse_operator(contract_name)` | Extrae operador del ultimo segmento del nombre de contrato |
| `scan_adm_structure(base: Path)` | Escanea subdirectorios ADM/, cuenta PDFs por fase de ciclo de vida, detecta clases ontologia |

**Modificaciones:**

- `build_contract_record()` — Ahora invoca `scan_adm_structure()`, `parse_contract_type()`, `parse_operator()`. Retorna campos adicionales: `adm_structure`, `contract_type`, `operator`
- `summarize()` — Incluye `adm_totals` con conteo de contratos con ADM, total PDFs en ADM, clases ontologia detectadas

**Nuevas constantes:**

- `CONTRACT_LIFECYCLE_MAP` — Dict de 6 subdirectorios → fases del ciclo de vida
- `FILENAME_ONTOLOGY_PATTERNS` — Lista de tuplas (regex_compilado, clase_ontologia)

### 3.4 `scripts/find_key_pdfs.py`

**Nuevas funciones:**

| Funcion | Descripcion |
|---------|-------------|
| `_classify_ontology_class(name_lower, path_lower)` | Clasifica archivo por nombre y ruta hacia clase ontologia BIEN |
| `_classify_lifecycle_phase(path_lower)` | Determina fase del ciclo de vida contractual segun ruta del archivo |
| `_score_contract_value(path, filename)` | Calcula score contractual (0-12) con razones, clase ontologia y fase de ciclo de vida |

**Nuevas constantes (4 conjuntos de keywords):**

- `CONTRACT_HIGH_KEYWORDS` (+5 pts) — minuta, contrato_principal, convenio, etc.
- `CONTRACT_LEGAL_KEYWORDS` (+4 pts) — otrosi, adicion, cesion, prorroga, etc.
- `CONTRACT_SUPPORT_KEYWORDS` (+3 pts) — acta_inicio, informe_cumplimiento, etc.
- `CONTRACT_LOW_KEYWORDS` (-1 pt) — factura, recibo, formato_vacio, etc.
- `CONTRACT_DIR_VALUE` (+3 pts) — bonus por estar en subdirectorio ADM/
- `CONTRACT_LIFECYCLE_MAP` — Mapeo subdirectorio → fase
- `FILENAME_ONTOLOGY_PATTERNS` — Patrones regex → clases ontologia

**Modificaciones al dataclass `PDFScore`:**

4 nuevos campos:
```python
contract_value: int = 0
ontology_class: str = ""
contract_lifecycle: str = ""
triple_score: int = 0      # info_value + vision_score + contract_value
```

**Nuevos argumentos CLI:**

- `--min-contract-value` (default: 3) — Umbral minimo de score contractual
- `--enable-contract-scoring` (flag) — Activa el scoring contractual

**Modificaciones a funciones existentes:**

- `score_document_from_pdf()` — Invoca `_score_contract_value()`, usa `max(info_score, cv_score)` para determinar tier
- `score_document()` — Misma integracion de scoring contractual
- `write_csv_report()` — 4 nuevas columnas: `contract_value`, `triple_score`, `ontology_class`, `contract_lifecycle`
- `main()` — Genera dos conjuntos de candidatos:
  - Geocientificos: `vision_candidates_prioritized_{ts}.csv` (existente)
  - Contractuales: `contract_candidates_prioritized_{ts}.csv` + `contract_candidates_paths_{ts}.txt` (nuevo)
  - Deduplicacion: candidatos contractuales excluyen documentos ya seleccionados como vision candidates

### 3.5 `scripts/interpret_with_ollama_vllm.py`

**Nuevas constantes:**

- `CONTRACT_SYSTEM_PROMPT` — Prompt especializado para analisis contractual: extrae partes, objeto, obligaciones, area, fechas, valores, modificaciones, estado
- `CONTRACT_PAGE_KEYWORDS` — 14 patrones regex para identificar paginas con contenido contractual relevante (clausulas, obligaciones, valores, firmas, etc.)

**Nuevas funciones:**

| Funcion | Descripcion |
|---------|-------------|
| `select_contract_candidate_pages(pdf_path, max_pages)` | Puntua paginas del PDF por keywords contractuales, valores monetarios, firmas. Selecciona las top-N mas relevantes |

**Nuevo argumento CLI:**

- `--contract-mode` (flag) — Activa modo contractual

**Modificaciones:**

- `call_ollama_vision()` — Nuevo parametro `contract_mode: bool = False`. Selecciona `CONTRACT_SYSTEM_PROMPT` y user prompt adecuado segun modo
- `process_pdf()` — Nuevo parametro `contract_mode: bool = False`. Usa `select_contract_candidate_pages` cuando esta en modo contractual
- `main()` — Propaga `args.contract_mode` a las funciones

**Modelo para contratos:** `kimi-k2.5:cloud` (modelo agentico de Ollama Cloud, superior para analisis legal/contractual vs `qwen3-vl:235b-cloud` para geocientific)

### 3.6 `scripts/prepare_visual_interpretation_manifest.py`

**Nuevas funciones:**

| Funcion | Descripcion |
|---------|-------------|
| `build_contract_body(raw)` | Normaliza JSON de interpretacion contractual a texto estructurado: Partes, Objeto, Obligaciones, Area, Fechas, Modificaciones, Valores, Estado, Hechos Relevantes |

**Nuevo argumento CLI:**

- `--contract-mode` (flag) — Activa modo contractual

**Modificaciones a `main()`:**

- En modo contractual: `collection_name = "docs_contractual"`, `staging_subdir = "docs_contractual"`
- Genera manifiesto: `docs_contractual_manifest.csv`
- Staging en: `staging/docs_contractual/`

### 3.7 `scripts/ingest_from_manifest.py`

**Modificaciones a `build_custom_metadata()`:**

Ahora extrae 3 campos adicionales del row del manifiesto:
- `ontology_class` — Clase de ontologia BIEN del documento
- `contract_lifecycle` — Fase del ciclo de vida contractual
- `contract_type` — Tipo de contrato (EPContract, TechnicalEvaluationContract, etc.)

**Modificaciones a `metadata_schema`:**

3 nuevos campos string en el schema de metadatos de la coleccion:
```python
{"name": "ontology_class", "type": "string"},
{"name": "contract_lifecycle", "type": "string"},
{"name": "contract_type", "type": "string"},
```

### 3.8 `scripts/run_vllm_pipeline.sh`

**Nuevas variables de entorno:**

| Variable | Default | Descripcion |
|----------|---------|-------------|
| `ENABLE_CONTRACT_SCORING` | `1` | Activa scoring contractual en Phase 2 |
| `MIN_CONTRACT_VALUE` | `3` | Umbral minimo de contract value |
| `SKIP_CONTRACT_PIPELINE` | `0` | Desactiva fases contractuales (4C/5C/6C) |
| `CONTRACT_CHUNK_SIZE` | `600` | Tamano de chunk para docs contractuales |
| `CONTRACT_CHUNK_OVERLAP` | `100` | Overlap de chunk para docs contractuales |
| `CONTRACT_MODEL` | `$OLLAMA_MODEL_AGENTIC` | Modelo para interpretacion contractual |

**Modificaciones a fases existentes:**

- Phase 2 (`find_key_pdfs.py`) — Agregados flags `--enable-contract-scoring` y `--min-contract-value`

**Nuevas fases (bloque contractual):**

- **Fase 4C** — Interpretacion VLLM contractual: `interpret_with_ollama_vllm.py --contract-mode` usando `CONTRACT_MODEL`
- **Fase 5C** — Normalizacion de manifiesto contractual: `prepare_visual_interpretation_manifest.py --contract-mode` → genera `docs_contractual_manifest.csv`
- **Fase 6C** — Ingesta a coleccion `docs_contractual`: `ingest_from_manifest.py` con `--enable-custom-metadata`, chunk size 600/100

---

## 4. Arquitectura del Pipeline Actualizado

```
Fase 1: classify_contracts.py        → Inventario + estructura ADM/
Fase 2: find_key_pdfs.py             → Triple scoring + candidatos duales
Fase 3: detect_vision_required.py    → Deteccion vision (geocientific)
                    │
        ┌───────────┴───────────┐
        │                       │
   GEOCIENTIFIC            CONTRACTUAL
        │                       │
Fase 4: interpret VLLM    Fase 4C: interpret VLLM
  (qwen3-vl:235b-cloud)     (kimi-k2.5:cloud)
        │                       │
Fase 5: normalize manifest Fase 5C: normalize manifest
  → docs_text/vision         → docs_contractual
        │                       │
Fase 6: ingest to Milvus  Fase 6C: ingest to Milvus
  (chunk 512/80)             (chunk 600/100)
        │                       │
   docs_text / docs_vision  docs_contractual
```

---

## 5. Sistema de Triple Scoring

| Componente | Rango | Proposito |
|------------|-------|-----------|
| Informational Value | 0-15 | Valor geocientific del contenido |
| Vision Score | 0-12 | Presencia de mapas, figuras, tablas |
| Contract Value | 0-12 | Valor contractual/legal/administrativo |
| **Triple Score** | **0-39** | **Suma de los tres componentes** |

**Desglose Contract Value:**
- Keywords alto valor: +5 pts (minuta, contrato, convenio)
- Keywords legales: +4 pts (otrosi, cesion, prorroga)
- Keywords soporte: +3 pts (acta_inicio, informe)
- Directorio ADM/: +3 pts bonus
- Keywords bajo valor: -1 pt (factura, recibo, formato_vacio)

---

## 6. Clases de Ontologia BIEN Soportadas

| Clase | Documentos Tipicos |
|-------|--------------------|
| Contract | Minuta, contrato principal |
| Addendum | Otrosi, adicion, modificacion |
| Resolution | Resolucion, acto administrativo |
| AssignmentAct | Cesion, transferencia |
| ExtensionAct | Prorroga, extension |
| SuspensionAct | Suspension |
| TerminationAct | Terminacion, liquidacion |
| MinutesDocument | Actas (inicio, seguimiento) |
| PolicyDocument | Polizas, garantias |
| AnnexDocument | TDR, pliegos, terminos de referencia |
| ContractDocument | Paz y salvo, certificados, estudios previos |
| LegalInstrument | Viabilidad juridica, conceptos juridicos |
| Agreement | Convenios, acuerdos |

---

## 7. Fases del Ciclo de Vida Contractual

| Fase | Subdirectorio ADM/ | Documentos |
|------|---------------------|------------|
| `pre_contractual` | 1-estudio de conveniencia, 2-eset, 3-viabilidad juridica | Estudios previos, ESET, viabilidad |
| `suscripcion_ejecucion` | 4-contrato | Minuta, polizas, acta inicio |
| `ejecucion` | 5-balance | Informes, balances, seguimiento |
| `cierre` | 6-paz y salvo | Paz y salvo, acta liquidacion |

---

## 8. Nueva Coleccion Milvus: `docs_contractual`

- **Embedding dimension:** 2048 (NV-EmbedQA-1B-v2)
- **Chunk size:** 600 tokens (vs 512 geocientific)
- **Chunk overlap:** 100 tokens (vs 80 geocientific)
- **Metadata schema:** contract_id, domain, contract_name, ontology_class, contract_lifecycle, contract_type

---

## 9. Ejecucion

### Pipeline completo (geocientific + contractual):
```bash
bash scripts/run_vllm_pipeline.sh
```

### Solo geocientific (sin contractual):
```bash
SKIP_CONTRACT_PIPELINE=1 bash scripts/run_vllm_pipeline.sh
```

### Solo contractual (saltando fases geocientific):
```bash
SKIP_PHASE_3=1 SKIP_PHASE_4=1 SKIP_PHASE_5=1 SKIP_PHASE_6=1 \
  bash scripts/run_vllm_pipeline.sh
```

---

## 10. Validacion

Todos los archivos pasaron validacion de sintaxis:

```bash
python3 -m py_compile scripts/classify_contracts.py          # OK
python3 -m py_compile scripts/find_key_pdfs.py               # OK
python3 -m py_compile scripts/interpret_with_ollama_vllm.py  # OK
python3 -m py_compile scripts/prepare_visual_interpretation_manifest.py  # OK
python3 -m py_compile scripts/ingest_from_manifest.py        # OK
bash -n scripts/run_vllm_pipeline.sh                         # OK
```

---

## 11. Proximos Pasos

1. **Piloto:** Ejecutar pipeline con 1-2 contratos que tengan carpetas ADM/ pobladas
2. **Validar `build_contract_body()`:** Verificar que la funcion en `prepare_visual_interpretation_manifest.py` se invoque correctamente en modo contractual
3. **Metricas:** Comparar cantidad y calidad de documentos contractuales ingestados vs excluidos anteriormente
4. **Ajuste de umbrales:** Calibrar `MIN_CONTRACT_VALUE` y keywords segun resultados del piloto
5. **Query testing:** Probar queries contractuales en el RAG (buscar clausulas, obligaciones, fechas de vencimiento)
