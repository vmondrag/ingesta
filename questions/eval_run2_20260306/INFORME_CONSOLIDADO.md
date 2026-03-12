# INFORME CONSOLIDADO - Evaluacion RAG Post-Ingesta VLLM

**Fecha:** 2026-03-06 21:09
**Modelo:** nvidia/llama-3.3-nemotron-super-49b-v1.5
**Pipeline RAG:** NVIDIA NIM (Milvus + NV-EmbedQA-1B-v2 + NV-RerankQA-1B-v2)
**Duracion total evaluacion:** 380.1s
**Contratos evaluados:** 4
**Total preguntas:** 55
**Preguntas aprobadas:** 54 (98.2%)
**Score promedio global:** 93.67%
**Baseline anterior (80 Qs, 4 CTs):** 79.56%

## 1. Resumen por Contrato

| Contrato | Dominio | Docs | Preguntas | Aprobadas | Score | Exactitud | Citas | Cobertura | Riesgo Aluc. | Completitud |
|----------|---------|-----:|:---------:|:---------:|:-----:|:---------:|:-----:|:---------:|:------------:|:-----------:|
| **144_2014** (COSLIMH2014) | slim_hole_drilling | 2071 | 15 | 15 (100.0%) | **94.06%** | 93.67% | 100.0% | 96.25% | 19.33% | 97.37% |
| **646_2023** (UTINFORSEIS) | seismic_processing | 1780 | 15 | 15 (100.0%) | **92.67%** | 92.33% | 100.0% | 93.33% | 20.0% | 95.33% |
| **225_2015** (GEOPROCESADOS) | geoprocessing | 150 | 10 | 10 (100.0%) | **95.5%** | 95.0% | 100.0% | 100.0% | 20.0% | 100.0% |
| **463_2021** (UPTC) | geological_mapping | 323 | 15 | 14 (93.3%) | **92.43%** | 92.13% | 100.0% | 92.42% | 19.33% | 94.69% |

## 2. Criterios de Evaluacion

### Formula de Scoring
```
Score = 0.30*Exactitud + 0.20*Citas + 0.20*Cobertura + 0.15*(100-Riesgo) + 0.15*Completitud
```

### Umbrales de Aprobacion

| Criterio | Umbral |
|----------|--------|
| Score total por pregunta | >= 70.0% |
| Citas minimas por pregunta | >= 1 |
| Score promedio por contrato | >= 75% |
| Tasa aprobacion por contrato | >= 80% |

### Dimensiones Evaluadas

| Dimension | Peso | Descripcion |
|-----------|:----:|-------------|
| Exactitud | 30% | Proxy de precision factual basado en riqueza + citas + bajo riesgo |
| Citas | 20% | Trazabilidad a documentos fuente del RAG |
| Cobertura | 20% | Extension y detalle de la respuesta |
| Riesgo alucinacion | 15% | Penaliza respuestas sin citas o con marcadores de incertidumbre |
| Completitud | 15% | Profundidad combinada (longitud + citas) |

### Criterios de Calibracion de Preguntas

Las preguntas fueron calibradas para:
1. **Evaluar capacidades del RAG textual** de forma justa (documentos SI ingestados)
2. **No depender exclusivamente de contenido visual** (mapas, figuras, secciones)
3. **Eliminar sesgo de ingesta incompleta** - solo contratos con ingesta exitosa
4. **Cubrir obligaciones contractuales BIEN** del agente energetico de IA:
   - Extraccion de datos contractuales y tecnicos
   - Recuperacion de informacion geologica/geofisica
   - Trazabilidad de fuentes documentales
   - Sintesis de hallazgos y recomendaciones
   - Cobertura multi-dominio (perforacion, sismica, cartografia, geoprocesamiento)

## 3. Comparativa con Baseline

| Metrica | Baseline (Feb 2026) | Post-VLLM (Mar 2026) | Delta |
|---------|:-------------------:|:--------------------:|:-----:|
| Score promedio | 79.56% | 93.67% | +14.11 |
| Preguntas evaluadas | 80 (4 CTs) | 55 (4 CTs) | +-25 |
| Tasa aprobacion | 82.5% | 98.2% | +15.7 |
| Contratos evaluados | 4 | 4 | +0 |
| Coleccion visual | No | Si (VLLM Qwen3-VL) | Nuevo |

## 4. Archivos Generados

| Archivo | Descripcion |
|---------|-------------|
| `144_2014/preguntas.txt` | Banco de preguntas calibradas |
| `144_2014/resultados.json` | Resultados detallados (preguntas + respuestas + metricas) |
| `144_2014/informe.md` | Informe individual del contrato |
| `646_2023/preguntas.txt` | Banco de preguntas calibradas |
| `646_2023/resultados.json` | Resultados detallados (preguntas + respuestas + metricas) |
| `646_2023/informe.md` | Informe individual del contrato |
| `225_2015/preguntas.txt` | Banco de preguntas calibradas |
| `225_2015/resultados.json` | Resultados detallados (preguntas + respuestas + metricas) |
| `225_2015/informe.md` | Informe individual del contrato |
| `463_2021/preguntas.txt` | Banco de preguntas calibradas |
| `463_2021/resultados.json` | Resultados detallados (preguntas + respuestas + metricas) |
| `463_2021/informe.md` | Informe individual del contrato |
| `INFORME_CONSOLIDADO.md` | Este informe |
| `metricas_globales.json` | Metricas consolidadas en JSON |

---

*Generado automaticamente por run_eval.py - 2026-03-06 21:09*