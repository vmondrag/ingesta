# Informe Temporal - Pipeline Contractual en Ejecucion

**Fecha inicio:** 2026-03-11 22:22:35 UTC (2do lanzamiento)
**Estado al momento de redaccion:** EN EJECUCION (Fase 1)
**PID principal:** 149872
**Autor:** Claude Opus 4.6

---

## 0. Historial de ejecuciones

| # | PID | Inicio | Fin | Estado | Motivo |
|---|-----|--------|-----|--------|--------|
| 1 | 132364 | 21:54:19 UTC | 22:20 UTC | **DETENIDO** | Terminado manualmente para agregar `--resume` a `interpret_with_ollama_vllm.py` |
| 2 | **149872** | 22:22:35 UTC | — | **EN EJECUCION** | Relanzamiento con soporte de resume |

### Mejora aplicada entre ejecuciones

Se agrego la flag `--resume` a `interpret_with_ollama_vllm.py`:
- Al iniciar, escanea `output_dir` buscando JSONs existentes
- Para cada PDF, verifica si ya existe un JSON con prefijo `{doc_stem}_`
- Si existe, imprime `SKIP (resume): already processed` y lo salta
- Tanto Fase 4 (geocientific) como Fase 4C (contractual) ahora pasan `--resume` automaticamente
- **Esto permite relanzar el pipeline ante interrupciones sin reprocesar documentos ya interpretados**

---

## 1. Que se esta ejecutando

Se lanzo el **pipeline contractual** sobre los 26 contratos ya procesados geocientificamente. El objetivo es identificar e ingestar los **documentos contractuales** (administrativos, legales, juridico-tecnicos) que fueron excluidos en los Runs 1/2/3 geocientificos (~22,195 documentos, 71.4% del corpus).

### Comando ejecutado

```bash
nohup bash -c 'SKIP_GEO_PIPELINE=1 \
  LIST_FILE=/home/user/ingesta/informe-ingestas/LISTA_INGESTA_DIRECTORIOS_FULL.md \
  ENABLE_CONTRACT_SCORING=1 \
  bash /home/user/ingesta/scripts/run_vllm_pipeline.sh' \
  > /home/user/ingesta/logs/contractual_pipeline_20260311_222235.log 2>&1 &
```

### Variables de control activas

| Variable | Valor | Efecto |
|----------|-------|--------|
| `SKIP_GEO_PIPELINE` | `1` | Omite fases geocientificas 3, 4, 5, 6 |
| `ENABLE_CONTRACT_SCORING` | `1` | Activa triple scoring contractual en Fase 2 |
| `MIN_CONTRACT_VALUE` | `3` | Umbral minimo de score contractual |
| `SKIP_CONTRACT_PIPELINE` | `0` | Fases contractuales 4C/5C/6C activas |
| `LIST_FILE` | `LISTA_INGESTA_DIRECTORIOS_FULL.md` | 26 contratos |

---

## 2. Fases que se ejecutaran

| Fase | Script | Estado | Descripcion |
|------|--------|--------|-------------|
| **1** | `classify_contracts.py` | **EN CURSO** | Clasifica 26 contratos, escanea estructura ADM/ |
| **2** | `find_key_pdfs.py` | PENDIENTE | Triple scoring (info + vision + contract), genera `contract_candidates_paths_*.txt` |
| **3** | `detect_vision_required.py` | OMITIDA | `SKIP_DETECT=1` |
| **4** | `interpret_with_ollama_vllm.py` | OMITIDA | `SKIP_GEO_INTERPRET=1` |
| **5** | `prepare_visual_interpretation_manifest.py` | OMITIDA | `SKIP_GEO_NORMALIZE=1` |
| **6** | `ingest_from_manifest.py` | OMITIDA | `SKIP_GEO_INGEST=1` |
| **4C** | `interpret_with_ollama_vllm.py --contract-mode --resume` | PENDIENTE | Interpreta docs contractuales con kimi-k2.5:cloud |
| **5C** | `prepare_visual_interpretation_manifest.py --contract-mode` | PENDIENTE | Normaliza JSON → .visual.txt + `docs_contractual_manifest.csv` |
| **6C** | `ingest_from_manifest.py` | PENDIENTE | Ingesta a coleccion `docs_contractual` (chunk 600/100) |

---

## 3. Contratos en proceso (26)

### 3.1 Contratos del Run 3 (18 originales)

| # | Contrato ID | Entidad | Directorio |
|---|-------------|---------|------------|
| 1 | 463_2021 | UPTC | `ORGANIZADO_463_2021_CT_ANH_UPTC` |
| 2 | BASE_DE_DATOS_ASSET_DB_2013 | ASSET_DB | `ORGANIZADO_BASE_DE_DATOS_ASSET_DB_2013` |
| 3 | 314_2015 | UTINTERV | `ORGANIZADO_314_2015_CT_ANH_UTINTERV` |
| 4 | 074_2005 | CARSON | `ORGANIZADO_074_2005_CT_ANH_CARSON` |
| 5 | 169_2012 | COGS | `ORGANIZADO_169_2012_CT_ANH_COGS` |
| 6 | GIS | GIS | `GIS` (0 PDFs — probablemente sin candidatos) |
| 7 | CBM | CBM | `CBM` |
| 8 | 315_2012 | SUNGEMINI | `ORGANIZADO_315_2012_CT_ANH_SUNGEMINI` |
| 9 | 2062057_2006 | C&CO/FONADE | `ORGANIZADO_2062057_2006_CTD_FONADE_C&CO_...` |
| 10 | 014_2010 | EAFIT | `ORGANIZADO_014_2010_CVI_ANH_EAFIT` |
| 11 | 2072122_2007 | G2SEISMIC | `ORGANIZADO_2072122_2007_CTD_FONADE_G2SEISMIC_...` |
| 12 | 431_2020 | UCALDAS | `ORGANIZADO_431_2020_CTI_ANH_UCALDAS` |
| 13 | 097_2005 | UTKPITALGEO | `ORGANIZADO_097_2005_CT_ANH_UTKPITALGEO` |
| 14 | 2101705_2010 | TMG/FONADE | `ORGANIZADO_2101705_2010_CTD_FONADE_TMG_...` |
| 15 | MULTICLIENTE | ABANICO_MAGDALENA | `MULTICLIENTE_ABANICO_MAGDALENA` |
| 16 | 058_2013 | ECOPETROL | `ORGANIZADO_058_2013_CVM_ANH_ECOPETROL` |
| 17 | 203_2012 | UTEXPLORASUR | `ORGANIZADO_203_2012_CT_ANH_UTEXPLORASUR` |
| 18 | 236_2021 | SGC | `ORGANIZADO_236_2021_CVID_ANH_SGC_...` |

### 3.2 Contratos agregados (Runs 1+2 + baseline)

| # | Contrato ID | Entidad | Run original | Docs VLLM previos |
|---|-------------|---------|-------------|-------------------:|
| 19 | 144_2014 | COSLIMHOLE | R2 | 2,071 |
| 20 | 646_2023 | UTINFORSEIS | R2 | 1,780 |
| 21 | 225_2015 | GEOPROCESADOS | R2 | 150 |
| 22 | 023_2009 | INVEMAR | R2 | 0 |
| 23 | BLOQUE_MORICHE | MORICHE | R2 | 0 |
| 24 | BLOQUE_PUT_6 | PUT_6 | R2 | 0 |
| 25 | SOL_3227 | SOL-3227 | R2 | 0 |
| 26 | 035_2008 | CARSON (baseline) | — | 7,324 (docs_content) |

---

## 4. Que se espera de esta ingesta

### 4.1 Resultado esperado

1. **Fase 2** generara `contract_candidates_paths_*.txt` con los PDFs que tienen `contract_value >= 3` (documentos contractuales relevantes: minutas, otrosi, actas, polizas, resoluciones, etc.)
2. **Fase 4C** interpretara cada PDF contractual candidato con el modelo **kimi-k2.5:cloud** (modelo agentico de Ollama Cloud, especializado en analisis legal/contractual), extrayendo: partes, objeto, obligaciones, area, fechas, valores, modificaciones, estado. Usa `--resume` para saltar PDFs ya interpretados.
3. **Fase 5C** normalizara los JSONs de interpretacion en archivos `.visual.txt` y generara `docs_contractual_manifest.csv`
4. **Fase 6C** ingestara los documentos normalizados a la nueva coleccion Milvus **`docs_contractual`** con chunking 600/100

### 4.2 Documentos contractuales objetivo

El pipeline busca en los 26 contratos documentos con las siguientes caracteristicas:

| Tipo | Keywords de scoring | Puntos | Clase ontologia BIEN |
|------|---------------------|-------:|----------------------|
| Minutas y contratos principales | minuta, contrato_principal, convenio | +5 | Contract |
| Modificaciones contractuales | otrosi, adicion, cesion, prorroga | +4 | Addendum, AssignmentAct, ExtensionAct |
| Documentos de cierre | terminacion, liquidacion | +4 | TerminationAct |
| Actas de seguimiento | acta_inicio, acta_cierre, informe_cumplimiento | +3 | MinutesDocument |
| Polizas y garantias | poliza, garantia | +3 | PolicyDocument |
| Resoluciones | resolucion, acto_administrativo | +4 | Resolution |
| Bonus por directorio ADM/ | ubicacion en subcarpeta ADM/ | +3 | — |

Los documentos con score < 3 (facturas, recibos, formatos vacios, caratulas) se excluyen automaticamente.

### 4.3 Coleccion destino

| Parametro | Valor |
|-----------|-------|
| Coleccion Milvus | `docs_contractual` |
| Embedding | NV-EmbedQA-1B-v2 (2048 dim) |
| Chunk size | 600 tokens |
| Chunk overlap | 100 tokens |
| Metadata schema | contract_id, domain, contract_name, ontology_class, contract_lifecycle, contract_type |

---

## 5. Archivos de seguimiento

### 5.1 Logs

| Archivo | Proposito |
|---------|-----------|
| `/home/user/ingesta/logs/vllm_pipeline_20260311_222235.log` | **Log principal del pipeline activo** |
| `/home/user/ingesta/logs/contractual_pipeline_20260311_222235.log` | Log de nohup wrapper |
| `/home/user/ingesta/logs/vllm_pipeline_20260311_215419.log` | Log del 1er intento (detenido, referencia) |

### 5.2 Outputs esperados (se generaran durante la ejecucion)

| Archivo | Fase | Proposito |
|---------|------|-----------|
| `logs/vllm_clasificacion_20260311_222235.json` | F1 | Clasificacion de 26 contratos con estructura ADM |
| `logs/contract_candidates_prioritized_*.csv` | F2 | CSV con scoring detallado de candidatos contractuales |
| `logs/contract_candidates_paths_*.txt` | F2 | Lista de rutas PDF para Fase 4C |
| `analysis_vllm_contractual/` | F4C | JSONs de interpretacion contractual |
| `manifests/docs_contractual_manifest.csv` | F5C | Manifest para ingesta |
| `logs/contractual_ingest_results_20260311_222235.csv` | F6C | Resultados de ingesta por documento |

---

## 6. Comandos para retomar el seguimiento

### Verificar si sigue corriendo

```bash
ps aux | grep 149872 | grep -v grep
```

### Ver log en tiempo real

```bash
tail -f /home/user/ingesta/logs/vllm_pipeline_20260311_222235.log
```

### Ver en que fase esta

```bash
grep "FASE\|SKIP\|ERROR\|WARN\|finalizado" /home/user/ingesta/logs/vllm_pipeline_20260311_222235.log
```

### Ver candidatos contractuales generados (despues de Fase 2)

```bash
ls -la /home/user/ingesta/logs/contract_candidates_*
wc -l /home/user/ingesta/logs/contract_candidates_paths_*.txt
```

### Ver resultados de ingesta (despues de Fase 6C)

```bash
ls -la /home/user/ingesta/logs/contractual_ingest_results_*.csv
head -5 /home/user/ingesta/logs/contractual_ingest_results_*.csv
```

### Verificar coleccion docs_contractual en Milvus

```bash
curl -s http://localhost:8082/v1/collection | python3 -m json.tool
```

---

## 7. Posibles escenarios al regresar

### Escenario A: Pipeline completado exitosamente

- El log termina con `Pipeline VLLM finalizado`
- `contractual_ingest_results_*.csv` existe con registros FINISHED
- La coleccion `docs_contractual` tiene documentos en Milvus
- **Accion:** Ejecutar evaluacion RAG con preguntas contractuales

### Escenario B: Pipeline fallo en alguna fase

- El log muestra ERROR o traceback
- **Acciones segun fase:**
  - F1/F2 fallo → revisar log, posible problema de I/O o permisos
  - F4C fallo → posible timeout de Ollama Cloud o rate limiting (revisar HTTP 429)
  - F5C fallo → revisar JSONs en `analysis_vllm_contractual/`
  - F6C fallo → verificar que ingestor-server esta activo (`curl localhost:8082/v1/health`)

### Escenario C: Pipeline aun corriendo

- PID 149872 sigue activo
- Verificar en que fase esta con `grep FASE` en el log
- Fase 4C es la mas lenta (interpretacion VLLM por Ollama Cloud)

### Escenario D: Pipeline termino pero sin candidatos contractuales

- El log muestra "No hay candidatos contractuales (archivo vacio)"
- Significa que Fase 2 no encontro documentos con `contract_value >= 3`
- **Accion:** Revisar CSV de scoring, considerar bajar `MIN_CONTRACT_VALUE` a 1 o 2

### Escenario E: Pipeline se interrumpio (crash, reinicio servidor, etc.)

- PID 149872 ya no existe y el log no muestra `Pipeline VLLM finalizado`
- **Accion:** Relanzar con el mismo comando. Gracias al `--resume`, la Fase 4C saltara los PDFs ya procesados:

```bash
nohup bash -c 'SKIP_GEO_PIPELINE=1 \
  LIST_FILE=/home/user/ingesta/informe-ingestas/LISTA_INGESTA_DIRECTORIOS_FULL.md \
  ENABLE_CONTRACT_SCORING=1 \
  bash /home/user/ingesta/scripts/run_vllm_pipeline.sh' \
  > /home/user/ingesta/logs/contractual_pipeline_$(date +%Y%m%d_%H%M%S).log 2>&1 &
```

---

## 8. Contexto tecnico de referencia

- **Documentacion del pipeline contractual:** `ingesta/scripts/2026_03_11_Update_Contractos_ingesta.md`
- **Plan y ontologia BIEN:** `ontologia/analisis_modelo_contractual_BIEN_Contratos.md`
- **Informe de ingesta geocientifica previo:** `ingesta/informe-ingestas/2026_03_11__Informe_avance_ingesta.md`
- **Descripcion del proceso optimo:** `ingesta/Flujo_Ingesta/proceso_ingesta_optimo.md`
- **Script principal:** `ingesta/scripts/run_vllm_pipeline.sh` (modificado 2026-03-11 para separar control geo/contractual + resume)
- **Configuracion de keywords:** `ingesta/config/contract_keywords.json`
- **Lista de contratos:** `ingesta/informe-ingestas/LISTA_INGESTA_DIRECTORIOS_FULL.md` (26 entradas)

---

*Informe temporal actualizado el 2026-03-11 22:23 UTC por Claude Opus 4.6*
*PID activo: 149872 | Log: vllm_pipeline_20260311_222235.log*
*Actualizar este informe con los resultados reales una vez finalice el pipeline*
