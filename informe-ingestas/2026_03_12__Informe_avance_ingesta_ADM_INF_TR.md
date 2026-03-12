# Informe de Avance: Ingesta Pipeline v2 Contractual (ADM/TR)
**Fecha:** 2026-03-12
**Servidor:** serverbien.local (NVIDIA NIM RAG Stack)
**Rama:** `feature/v2-contractual`
**Commits:** `c40238c` (backup v1) → `30c8b3d` (piloto 3) → `a5538b3` (17 contratos)

---

## 1. Resumen Ejecutivo

Se implemento y ejecuto el pipeline v2 de ingesta contractual tripartito (ADM/INF/TR) alineado con la ontologia BIEN de la ANH. Se procesaron **17 contratos** con estructura ADM/ y/o TR/, generando **616 documentos** indexados en las colecciones Milvus `docs_contractual` y `docs_contractual_tr`.

La evaluacion Q/A muestra **88% de precision** (15/17 preguntas respondidas correctamente) con un promedio de 10 citas por consulta y 5.2s de latencia.

---

## 2. Alcance de la Ingesta

### 2.1 Contratos Procesados (17 de 26)

| # | Contrato | Tipo | Operador | ADM | TR | Periodo |
|---|----------|------|----------|----:|---:|---------|
| 1 | 463_2021 | CT | UPTC | 85 | 0 | 2021 |
| 2 | 431_2020 | CTI | UCaldas | 103 | 1 | 2020 |
| 3 | 314_2015 | CT | UTINTERV | 48 | 1 | 2015 |
| 4 | 236_2021 | CVID | SGC | 160 | 0 | 2021 |
| 5 | 144_2014 | CT | COSLIMH2014 | 42 | 5 | 2014 |
| 6 | 646_2023 | CT | UTINFORSEIS | 42 | 3 | 2023 |
| 7 | 058_2013 | CVM | ECOPETROL | 26 | 0 | 2013 |
| 8 | 225_2015 | CT | GEOPROCESADOS | 11 | 5 | 2015 |
| 9 | 2072122_2007 | CTD | G2SEISMIC | 20 | 6 | 2007 |
| 10 | 2101705_2010 | CTD | TMG | 9 | 2 | 2010 |
| 11 | 169_2012 | CT | COGS | 4 | 2 | 2012 |
| 12 | 074_2005 | CT | CARSON | 2 | 1 | 2005 |
| 13 | 2062057_2006 | CTD | C&CO | 2 | 2 | 2006 |
| 14 | ASSET_DB_2013 | - | - | 0 | 1 | 2013 |
| 15 | 097_2005 | CT | UTKPITALGEO | 12 | 1 | 2005 |
| 16 | 203_2012 | CT | UTEXPLORASUR | 1 | 3 | 2012 |
| 17 | 014_2010 | CVI | EAFIT | 15 | 1 | 2010 |
| | **TOTAL** | | | **582** | **34** | |

### 2.2 Directorios Sin Estructura ADM/TR (9 de 26)

Los siguientes directorios no tienen carpetas ADM/ ni TR/ con `.content.md`:
- `GIS` — Datos GIS puros
- `CBM` — Directorio de Coal Bed Methane (vacio)
- `ORGANIZADO_315_2012_CT_ANH_SUNGEMINI` — Sin contenido procesado
- `MULTICLIENTE_ABANICO_MAGDALENA` — Dataset multicliente
- `023_2009_CV_INVEMAR` — Sin estructura ORGANIZADO
- `BLOQUE_MORICHE` — Bloque exploratorio
- `BLOQUE_PUT_6` — Bloque exploratorio
- `SOL-3227` — Solicitud individual

---

## 3. Pipeline v2 Implementado

### 3.1 Arquitectura

```
Fase 0: detect_contract_structure.py
    ↓ (contract_structures_all17.json)
Fase 3b: generate_contractual_staging.py
    ↓ (staging/*.contractual.txt + *.tr.txt)
    ↓ (manifests/*.csv)
Ingesta: ingest_from_manifest.py
    ↓ (Milvus: docs_contractual + docs_contractual_tr)
```

### 3.2 Componentes Creados/Modificados

| Archivo | Descripcion | Estado |
|---------|-------------|--------|
| `config/contract_keywords.json` | Mapeo adaptativo subcarpetas, ontologia, scoring | Modificado |
| `config/all_contracts_v2.txt` | Lista 17 contratos con rutas | Nuevo |
| `config/pilot_v2_contracts.txt` | 3 contratos piloto iniciales | Nuevo |
| `scripts/detect_contract_structure.py` | Fase 0: deteccion ADM/INF/TR | Nuevo (235 lineas) |
| `scripts/generate_contractual_staging.py` | Fase 3b: staging + manifiestos | Nuevo (449 lineas) |
| `scripts/ingest_from_manifest.py` | Ingesta a Milvus | Sin cambios (ya soportaba metadata v2) |

### 3.3 Scoring y Filtrado

De **1,946 documentos ADM** originales, el sistema de scoring filtro a **712** (37% de conversion):

| Fase | Score | Criterio |
|------|-------|----------|
| Filtro min_contract_value=3 | < 3 puntos | Excluye comunicaciones, memorandos internos |
| Subfolder bonus | +2 a +5 | Contrato (+5), Paz y Salvo (+4), ESET (+3) |
| High keywords | +5 | minuta, contrato_principal, convenio |
| Legal keywords | +4 | otrosi, adicion, cesion, liquidacion |
| Low keywords | -2 | factura, indice, formato_vacio |

### 3.4 Clasificacion Ontologica BIEN

| Clase Ontologica | Cantidad | Ejemplo |
|------------------|----------|---------|
| ContractDocument | 281 | Balances, informes, paz y salvo |
| TerminationAct | 186 | Actas de liquidacion y terminacion |
| Addendum | 118 | Otrosi, adiciones, modificaciones |
| Agreement | 37 | Convenios interadministrativos |
| Contract | 17 | Minutas contractuales |
| AnnexDocument | 42 | Terminos de referencia (TR/) |
| LegalInstrument | 14 | Viabilidades juridicas |
| MinutesDocument | 22 | Actas de inicio y reunion |
| Resolution | 8 | Resoluciones administrativas |
| PolicyDocument | 1 | Polizas de garantia |
| ExtensionAct | 2 | Prorrogas |

### 3.5 Distribucion por Fase del Ciclo Contractual

| Fase | Docs | % |
|------|------|---|
| ejecucion | 323 | 45.4% |
| cierre | 235 | 33.0% |
| suscripcion_ejecucion | 75 | 10.5% |
| pre_contractual | 58 | 8.1% |
| suscripcion | 21 | 2.9% |

---

## 4. Colecciones Milvus

### 4.1 Estado Actual

| Coleccion | Docs | Tipo | Metadata |
|-----------|------|------|----------|
| `docs_contractual` | 582 | ADM/ | ontology_class, contract_lifecycle, contract_type, contract_id |
| `docs_contractual_tr` | 34 | TR/ | ontology_class (AnnexDocument), contract_lifecycle (pre_contractual) |
| `docs_content` | ~25 contratos | INF/ (v1) | Solo docs procesados por VLLM pipeline |
| `gis_metadata` | GIS | Shapefiles | Metadata geografica |
| `well_logs` | LAS | Registros | Metadata de pozo |

### 4.2 Ingesta ADM

- **Intentados:** 712
- **Exitosos:** 554 nuevos + 28 piloto previo = **582 unicos**
- **Duplicados:** 158 (28 piloto + 109 contrato 236_2021 + 21 otros)
- **Tiempo total:** ~35 minutos (~3s/documento)

### 4.3 Ingesta TR

- **Intentados:** 34
- **Exitosos:** 29 nuevos + 5 piloto previo = **34 unicos**
- **Duplicados:** 5 (piloto)
- **Tiempo total:** ~2 minutos

---

## 5. Evaluacion Q/A

### 5.1 Resultados

Se evaluaron **17 preguntas** distribuidas en 3 categorias:

| Categoria | Preguntas | OK | % | Promedio Palabras | Latencia |
|-----------|-----------|---:|---|------------------:|---------:|
| ADM | 9 | 8 | 89% | 90 | 3.5s |
| TR | 4 | 4 | 100% | 172 | 5.9s |
| INF | 4 | 3 | 75% | 205 | 8.4s |
| **TOTAL** | **17** | **15** | **88%** | **137** | **5.2s** |

- **Citas por consulta:** 10 (maximo del servidor NIM)
- **Modelo LLM:** Nemotron-Super-49B-v1.5

### 5.2 Detalle por Pregunta

| ID | Cat | Status | Palabras | Hallazgo |
|----|-----|--------|----------|----------|
| ADM-01 | ADM | OK | 196 | Justificacion ESET CBM 014-2010 extraida correctamente |
| ADM-05 | ADM | OK | 58 | Objeto contrato 097-2005 sismica 2D Cesar-Rancheria |
| ADM-06 | ADM | OK | 64 | Objeto contrato 203-2012 programa sismico |
| ADM-08 | ADM | PARCIAL | 148 | Comparo 2 de 3 contratos (014 no recuperado en contexto) |
| ADM-N1 | ADM | OK | 32 | UPTC: prospectividad VMM Norte + Cesar-Rancheria |
| ADM-N2 | ADM | OK | 52 | COGS: 2 otrosi (pago + prorroga 30 dias) |
| ADM-N3 | ADM | OK | 76 | COSLIMH: 5 pozos Slim Hole Sinu-San Jacinto |
| ADM-N4 | ADM | OK | 135 | INFORSEIS: sismica 3D PSTM preservacion amplitudes |
| ADM-N5 | ADM | OK | 51 | SGC: Paleozoico Fase III |
| TR-02 | TR | OK | 209 | Productos Montes de Maria: mapas, SEGY, informes |
| TR-04 | TR | OK | 64 | Formatos: SEGY, LAS, shapefiles confirmados |
| TR-N1 | TR | OK | 279 | G2 SEISMIC: 338 km 2D Choco-Buenaventura |
| TR-N2 | TR | OK | 136 | COSLIMH: PDT, informes mensuales, PMA por pozo |
| INF-01 | INF | OK | 215 | CBM Amaga: carbones bituminosos, desorcion metano |
| INF-10 | INF | PARCIAL | 174 | Multi-hop parcial: falta info formaciones sin INF/ |
| INF-N1 | INF | OK | 199 | Cuencas identificadas: VMM, VIM, Cesar-Rancheria, SSJ, Atrato |
| INF-N2 | INF | OK | 233 | Tipos: sismica 2D/3D, gravimetria, perforacion, CBM |

### 5.3 Hallazgos Clave de la Evaluacion

1. **ADM funciona excelente**: el RAG extrae objeto contractual, otrosi, fases y montos con precision
2. **TR responde completamente**: productos entregables, formatos y requisitos tecnicos
3. **INF es parcial (esperado)**: sin documentos INF/ ingestados, el RAG infiere informacion tecnica indirecta de los ESET y minutas, pero no puede hacer correlaciones geologicas profundas
4. **Cross-contract tiene limitaciones**: cuando se piden 3 contratos en una sola consulta, el retriever a veces no recupera los 3 en el contexto (ventana de 10 chunks)

---

## 6. Tipos Contractuales Cubiertos

| Prefijo | Ontologia BIEN | Cantidad | Ejemplo |
|---------|----------------|----------|---------|
| CT | EPContract | 9 | 097_2005, 314_2015, 646_2023 |
| CTD | DelegationContract | 3 | 2062057_2006, 2072122_2007, 2101705_2010 |
| CVM | FrameworkAgreement | 1 | 058_2013 (Ecopetrol) |
| CVI | ResearchAgreement | 1 | 014_2010 (EAFIT) |
| CTI | TechnicalEvaluationContract | 1 | 431_2020 (UCaldas) |
| CVID | InteradminAgreement | 1 | 236_2021 (SGC) |

---

## 7. Cuencas Sedimentarias Cubiertas

| Cuenca | Contratos | Tipo de Estudio |
|--------|-----------|-----------------|
| Cesar-Rancheria | 097_2005, 463_2021 | Sismica 2D, prospectividad |
| Sinu-San Jacinto | 144_2014, 169_2012, 203_2012 | Pozos Slim Hole, sismica 2D |
| Valle Medio del Magdalena (VMM) | 463_2021 | Prospectividad, corredores |
| Valle Inferior del Magdalena (VIM) | 646_2023 | Sismica 3D |
| Atrato-San Juan | 2072122_2007 | Sismica 2D (338 km) |
| Choco-Pacifico | 2072122_2007, 225_2015 | Sismica 2D, reprocesamiento |
| Cordillera Oriental | 074_2005 (035_2008 Carson) | Gravimetria, magnetometria |
| Catatumbo | 2101705_2010 | Sismica 2D |
| Amaga/Guaduas | 014_2010 | CBM (Coal Bed Methane) |
| Paleozoico | 236_2021 | Evaluacion fase III (SGC) |

---

## 8. Proximos Pasos

### 8.1 Corto Plazo
- [ ] Ingestar documentos INF/ de los 17 contratos (94,336 .content.md disponibles)
- [ ] Ejecutar evaluacion Q/A completa (45 preguntas del archivo qa_v2)
- [ ] Optimizar cross-contract retrieval (ampliar chunks o usar re-ranking)

### 8.2 Mediano Plazo
- [ ] Escalar a los 320+ contratos del repositorio ANH
- [ ] Implementar Fase 7: documentos ancla con modelos frontier (Opus 4.6, GPT 5.4)
- [ ] Crear coleccion `docs_inf_technical` con metadata BIEN para informes geocientificos
- [ ] Integrar scoring triple (informational_value + vision_score + contract_value)

### 8.3 Mejoras Identificadas
- **Deduplicacion**: el contrato 236_2021 (SGC) tiene alta redundancia (109 duplicados) — implementar dedup por hash de contenido
- **Clasificacion ontologica**: refinar regex para distinguir mejor Resolution vs Contract en documentos con nombres ambiguos
- **INF prioritario**: para los 17 contratos, ingestar primero los informes finales de interpretacion (mayor valor informacional)

---

## 9. Archivos Generados

| Archivo | Descripcion |
|---------|-------------|
| `config/all_contracts_v2.txt` | Lista de 17 contratos |
| `config/contract_keywords.json` | Configuracion scoring y ontologia |
| `logs/contract_structures_all17.json` | Estructuras detectadas (Fase 0) |
| `logs/ingesta_adm_all17_*.json` | Resultados ingesta ADM |
| `logs/ingesta_tr_all17_*.json` | Resultados ingesta TR |
| `manifests/docs_contractual_manifest.csv` | Manifiesto ADM (712 filas) |
| `manifests/docs_contractual_tr_manifest.csv` | Manifiesto TR (34 filas) |
| `questions/qa_v2_contractual_piloto_3contratos.md` | 45 preguntas evaluacion |
| `logs/eval_qa_v2_17contratos.json` | Resultados evaluacion Q/A |

---

*Generado automaticamente por el pipeline v2 contractual — 2026-03-12*
*Modelo de ingesta: NVIDIA NIM RAG (Nemotron-Super-49B-v1.5 + nemoretriever-embedding)*
*Clasificacion ontologica: BIEN ANH v2*
