# Estrategia de Ingesta y Evaluacion Avanzada para NIM RAG

Fecha: 2026-02-19
Actualizado: 2026-02-20
Autor: CODEX

## 0. Alcance y fuentes

Este documento consolida y mejora las estrategias de:
- `ingesta/Documentos/PLAN_Implementacion_Software_Multiagentes.md`
- `ingesta/Documentos/PLAN_Ingesta_Multiagentes_Especializados.md`

Tambien usa evidencia operativa de:
- `ingesta/logs/evaluacion_experta_CT_035_2008_060_2005_440_2020_535_2018_20260218.md`
- `ingesta/logs/evaluacion_experta_060_v3_20260218.md`
- `ingesta/logs/evaluacion_experta_440_v3_20260218.md`
- `ingesta/logs/evaluacion_experta_535_v3_20260218.md`

Rutas objetivo del proceso:
- Fuente contractual: `/mnt/RepositorioGG/Contratos VT/`
- Fuente procesada: `/mnt/FDATA/F-DATA-PDF/`

Nota de trazabilidad: no se encontro en el workspace el archivo `ingesta/Documentos/Documento/2026_02_18_PLAN_INGESTA_AVANZADO.md`. Esta propuesta se construye con las dos estrategias existentes y los reportes de evaluacion.

## 1. Reflexion estrategica (sintesis)

### 1.1 Lo fuerte del plan de implementacion
- Es ejecutable por fases y orientado a software real.
- Define scripts concretos (clasificacion, orquestacion, normalizacion Tier 2, validacion).
- Prioriza metadatos operativos (`contract_id`, `domain`) y reduce riesgo de mezcla.

### 1.2 Lo fuerte del plan de ingesta multiagente
- Tiene profundidad de dominio geocientifico (8 agentes, ontologias, thresholds).
- Define criterios de calidad RAG por dominio y bateria de preguntas.
- Incluye piloto y escalamiento batch.

### 1.3 Brecha principal a cerrar
- Falta una estrategia formal para PDFs con alta carga visual (figuras, mapas, secciones, tablas escaneadas).
- La evidencia muestra que el scoring automatico sobreestima calidad cuando hay contaminacion de citas o cobertura incompleta.
- Se necesita evaluacion avanzada con juez experto externo (OPUS 4.6 / GPT 5.2) y pruebas A/B de enriquecimiento visual.

## 2. Diagnostico base (estado actual)

Con base en los reportes del 2026-02-18:
- Score experto consolidado en 4 contratos: `79.56%`.
- Diferencia promedio auto vs experto: `-8.77` puntos.
- Caso critico: CT 060/2005 con `68.25%` experto y contaminacion inter-contrato.
- Hallazgo recurrente: limitaciones en preguntas que exigen lectura de imagenes o evidencia visual compleja.

Conclusion: el sistema ya responde bien en texto tecnico puro, pero necesita una capa multimodal selectiva y una validacion mas estricta de grounding.

## 3. Estrategia recomendada (mejor opcion)

### 3.1 Estrategia objetivo
Aplicar una arquitectura hibrida de 3 capas:
1. Ingesta base multiagente por dominio para texto estructurado.
2. Enriquecimiento visual selectivo para documentos tipo Informe.
3. Evaluacion avanzada con jueces OPUS 4.6 / GPT 5.2 sobre NIM RAG local.

### 3.2 Principios de diseno
- Priorizar calidad de evidencia antes que volumen bruto.
- Ingestar por valor informacional, no por "todo igual".
- Mantener trazabilidad de cada dato a contrato, documento, pagina y figura.
- Medir mejora real con A/B, no por percepcion.

## 4. Pipeline propuesto de ingesta integral

### 4.0 Flujo operativo end-to-end
Pipeline recomendado con artefactos concretos:
1. `docs_content_manifest.csv` por contrato.
2. Deteccion `vision_required` por heuristica trazable.
3. Ejecucion multimodal OPUS/GPT solo sobre candidatos.
4. Normalizacion de salida multimodal a schema canonico.
5. Carga de `docs_visual_interpretation` en NIM RAG local.
6. Evaluacion A/B y decision de reingesta.

### Fase A. Catalogacion y clasificacion de contratos
- Tomar contratos desde `/mnt/RepositorioGG/Contratos VT/`.
- Resolver correspondencia hacia version procesada en `/mnt/FDATA/F-DATA-PDF/`.
- Clasificar por dominio (8 agentes) y por nivel de madurez (Tier 1, Tier 2).

### Fase B. Ingesta base textual
- Mantener colecciones globales por tipo de dato (no por contrato):
  - `docs_content`
  - `gis_metadata`
  - `well_logs`
- Incluir metadata obligatoria por documento:
  - `contract_id`, `contract_name`, `domain`, `doc_type`, `source_rel_path`, `checksum`

### Fase C. Deteccion de PDFs de alta complejidad visual
Marcar un PDF como `vision_required=true` con score compuesto explicable:
- `+1` si extension es PDF.
- `+2` si ruta/titulo contiene keywords visuales (`informe`, `figura`, `mapa`, `seccion`, etc.).
- `+2` si `numberOfPages >= umbral` (recomendado: 40).
- `+3` si `hasTextContent=false` en metadata.
- `+2` si densidad OCR es baja (`chars/page < umbral`, recomendado: 1200).

Regla recomendada inicial:
- `vision_required=true` si `score >= 5` y el archivo es PDF.

Artefactos de salida:
- Reporte JSON y CSV por contrato con score y razones.
- Lista de documentos candidatos para OPUS/GPT.

### Fase D. Interpretacion de imagenes con OPUS 4.6 o GPT 5.2
Para cada PDF `vision_required=true`:
1. Render de paginas a imagen (300 DPI recomendado).
2. Seleccion de paginas clave por heuristica (titulos de figuras, tablas, mapas, secciones).
3. Analisis multimodal con OPUS 4.6 o GPT 5.2.
4. Salida estructurada por pagina/figura en JSON y markdown tecnico.
5. Ingesta de resultados en coleccion separada `docs_visual_interpretation`.

Reglas de calidad de interpretacion:
- Cada hecho numerico debe incluir unidad o contexto.
- Cada interpretacion debe apuntar a `page` y, si aplica, `figure_id`.
- Incluir `confidence` por item para priorizar relectura en casos ambiguos.

Formato minimo de salida por pagina:
```json
{
  "contract_id": "060_2005",
  "source_doc": "INFORME_FINAL_...pdf",
  "page": 128,
  "figure_id": "Figura 23",
  "evidence_type": "image_interpretation",
  "summary": "...",
  "extracted_facts": ["..."],
  "numeric_values": [{"name": "fold", "value": 180, "unit": "-"}],
  "geoscience_entities": ["Fm Iro", "Atrato-San Juan"],
  "confidence": 0.82
}
```

### Fase E. Indexacion final para NIM RAG local
- Consultas RAG deben recuperar en paralelo:
  - `docs_content` (texto)
  - `docs_visual_interpretation` (evidencia de imagen)
  - `gis_metadata` y `well_logs` cuando aplique
- Re-ranking final por `contract_id` y `domain` para evitar contaminacion cruzada.

### Fase F. Guardrails de retrieval para evitar contaminacion
- Filtro duro por `contract_id` en pruebas de contrato unico.
- Penalizacion de rerank para chunks sin `contract_id` o de contrato distinto.
- Excluir por defecto documentos con `analysis_status=pending`.
- Prueba de leakage en cada corrida (`CrossContractLeakage`).

## 5. Politica de metadata: cargar todo o solo lo que aporta valor

### 5.1 Decision recomendada
No ingerir todos los `*.metadata.json` como documentos completos en el indice vectorial.

### 5.2 Regla de valor
- Todos los metadata se parsean y se guardan en storage/indice estructurado.
- Solo se vectoriza texto de metadata con alto valor semantico.

### 5.3 Campos recomendados para indexacion semantica
- `title`
- `description`
- `keywords`
- `spatialCoverage`
- `contractNumber`
- `category`
- `theme`
- `qualityStatus`
- `hasTextContent`
- `numberOfPages`

### 5.4 Campos para filtro operativo (no vectorizar)
- `storageLocation`
- `created`, `modified`
- `Checksum`, `ChecksumAlgorithm`
- `sourceSystem`, `extractionMethod`
- `publisher`, `responsibleArea`

### 5.5 Criterio de inclusion de metadata como "documento"
Vectorizar metadata completa solo si:
- `description` tiene contenido tecnico util real, o
- el documento fuente carece de `content.md`, o
- el metadata agrega contexto geologico que no aparece en el texto extraido.

## 6. Estrategia de pruebas avanzadas (OPUS 4.6 / GPT 5.2)

## 6.1 Objetivo de prueba
Evaluar capacidad real del NIM RAG local con y sin enriquecimiento visual.

## 6.2 Diseno A/B principal
- A0: NIM RAG actual (baseline).
- A1: NIM + politica de metadata optimizada.
- A2: NIM + enriquecimiento visual generado por OPUS 4.6.
- A3: NIM + enriquecimiento visual generado por GPT 5.2.
- A4: NIM + fusion OPUS+GPT para paginas criticas.

## 6.3 Banco de pruebas sugerido
- Minimo 12 contratos en piloto extendido.
- Minimo 25 preguntas por contrato:
  - 10 textuales tecnicas
  - 8 numericas/parametricas
  - 5 visuales (figuras/mapas/tablas)
  - 2 de control de contaminacion inter-contrato

## 6.4 Metricas clave
- `ExpertScore`: score compuesto evaluado por juez externo.
- `CitationPrecision@contract`: % citas del contrato correcto.
- `Groundedness`: % afirmaciones soportadas por evidencia citada.
- `NumericAccuracy`: exactitud de valores numericos criticos.
- `HallucinationRisk`: contenido no soportado.
- `VisionDelta`: mejora en preguntas visuales (A2/A3 vs A0).
- `CrossContractLeakage`: tasa de mezcla de contratos.
- `Latency p50/p95`: tiempo de respuesta.

Formula recomendada (mantener continuidad con evaluaciones existentes):

`Score = 0.30 Exactitud + 0.20 Citas + 0.20 Cobertura + 0.15 (100 - RiesgoAlucinacion) + 0.15 Completitud`

## 6.5 Umbrales de aprobacion (Go/No-Go)

Se validaron umbrales en dos puertas de decision:

### Gate 1 (Piloto Operativo)
- `ExpertScore global >= 80%`
- `CitationPrecision@contract >= 85%`
- `HallucinationRisk <= 35%`
- `VisionDelta >= +8 puntos` en set visual
- `CrossContractLeakage <= 15%`
- `CT060 >= 72%`

### Gate 2 (Produccion Controlada)
- `ExpertScore global >= 85%`
- `CitationPrecision@contract >= 92%`
- `HallucinationRisk <= 30%`
- `VisionDelta >= +12 puntos` en set visual
- `CrossContractLeakage <= 8%`
- `CT060 >= 78%`

## 6.6 Validacion tecnica de umbrales (equipo tecnico CODEX)

Validacion basada en reporte consolidado de 4 contratos (2026-02-18):
- Score experto promedio observado: `79.56%`.
- Citas promedio observadas: `88.16%`.
- Riesgo alucinacion promedio: `34.56%`.
- Caso critico CT060: `68.25%` experto y `72.50%` citas correctas.
- Evidencia de calibracion guardada en: `ingesta/logs/validacion_umbrales_20260220.json`.

Resultado cuantitativo de escenarios:
- Gate 1 (piloto): `2/4` contratos pasan (CT035 y CT440).
- Gate 2 (produccion): `0/4` contratos pasan con el estado actual.

Resultado de calibracion:
- Umbral unico estricto (85/92/30) para todos desde el inicio bloquea avance en piloto.
- Umbral gradual (Gate 1 -> Gate 2) permite iterar y cerrar brechas reales sin bajar el estandar final.

Decision tecnica:
- Mantener Gate 2 como objetivo productivo.
- Operar con Gate 1 durante piloto multimodal, con fecha de salida obligatoria a Gate 2.

## 7. Orquestacion y eficiencia operativa

### 7.1 Prioridad de ejecucion
1. Tier 1 alto valor (informes finales, contratos tecnicos troncales).
2. Tier 1 restante.
3. Tier 2 normalizado.
4. Re-ingesta dirigida por fallos de metricas.

### 7.2 Control de costo y throughput
- Ejecutar vision solo en `vision_required=true`.
- Limitar analisis multimodal a paginas candidatas, no todo el PDF.
- Cachear resultados de interpretacion por `checksum+page`.
- Reusar chunks enriquecidos en reingestas.

### 7.3 Colecciones recomendadas finales
- `docs_content`
- `docs_visual_interpretation`
- `gis_metadata`
- `well_logs`
- `docs_metadata_light` (opcional, solo campos de alto valor)

## 8. Plan de implementacion sugerido (4 semanas)

### Semana 1
- Mapear contratos origen-destino.
- Ajustar clasificacion y metadata minima obligatoria.
- Cerrar baseline A0 y A1.

### Semana 2
- Implementar detector de documentos visuales.
- Implementar pipeline de extraccion multimodal (OPUS/GPT).
- Ingestar `docs_visual_interpretation`.

### Semana 3
- Ejecutar pruebas A2 y A3 con banco extendido.
- Medir metricas por dominio y por contrato.
- Afinar filtros anti-contaminacion.

### Semana 4
- Ejecutar A4 (fusion) solo en contratos criticos.
- Comparar costo/beneficio final.
- Declarar estrategia productiva y plan de batch total.

## 9. Riesgos y mitigacion

- Riesgo: sobrecosto por vision en todo el corpus.
  - Mitigacion: vision selectiva por heuristicas y cache.

- Riesgo: ruido en metadata vectorizada.
  - Mitigacion: politica de campos de alto valor y filtrado estricto.

- Riesgo: mezcla de citas entre contratos.
  - Mitigacion: filtros duros por `contract_id` y reranking con penalizacion cross-contract.

- Riesgo: inconsistencia entre OPUS y GPT.
  - Mitigacion: consenso por reglas (coincidencia en hechos criticos) y revision manual de desacuerdos.

## 10. Recomendacion final

La mejor estrategia para ANH/Bien, con equilibrio calidad-costo, es:
- Mantener la base multiagente por dominio ya definida.
- No ingerir metadata completa de forma masiva; usar metadata de alto valor.
- Incorporar una capa multimodal selectiva para Informes y PDFs visuales.
- Validar todo con pruebas A/B y jueces expertos OPUS 4.6 / GPT 5.2.

Esto maximiza calidad RAG del NIM local, reduce alucinacion y mejora de forma medible las respuestas en casos donde hoy falla la lectura de evidencia visual.

## 11. Primera entrega tecnica implementada

Entregables ya implementados en scripts:
- `ingesta/scripts/detect_vision_required.py`
  - Detecta candidatos visuales desde `docs_content_manifest.csv`.
  - Produce reportes JSON/CSV y lista de candidatos.
  - Opcional: genera placeholders para pruebas.

- `ingesta/scripts/prepare_visual_interpretation_manifest.py`
  - Convierte salidas JSON de OPUS/GPT a staging + manifest de `docs_visual_interpretation`.
  - Soporta layout por contrato.

- `ingesta/scripts/run_ingesta_visual_collection.sh`
  - Ingesta la coleccion visual con `ingest_from_manifest.py`.

- `ingesta/scripts/run_piloto.sh`
  - Soporte opcional integrado para detector visual por contrato:
    - `ENABLE_VISION_DETECTOR=1`
    - `EMIT_VISION_PLACEHOLDERS=1`
    - `ENABLE_VISION_INGEST=1`

- `ingesta/scripts/run_ingesta_contenido_total.sh`
  - Soporte opcional para ingesta de `docs_visual_interpretation`:
    - `ENABLE_VISUAL_COLLECTION=1`
    - `VISUAL_MANIFEST=...`
    - `VISUAL_COLLECTION=docs_visual_interpretation`
