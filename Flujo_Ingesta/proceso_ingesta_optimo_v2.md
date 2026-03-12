# Proceso de Ingesta Optimo v2 — Ingesta Tripartita ADM/INF/TR con Ontologia BIEN

**Autor:** Claude Code (Opus 4.6)
**Fecha:** 2026-03-12
**Version:** 2.0
**Servidor:** serverbien (192.168.60.52)
**Sistema RAG:** NVIDIA NIM RAG + Milvus + Nemotron-Super-49B-v1.5
**Base:** `proceso_ingesta_optimo.md` (v1.0, 2026-03-11)
**Ontologia:** `BIEN_Ontologia_Semantica_Contrato_Mejorada.ttl` + `Anexo 11 – BIEN ANH.ttl`

---

## Tabla de Contenidos

1. [Motivacion: Del Sesgo Geocientífico a la Completitud Contractual](#1-motivacion)
2. [Modelo de Conocimiento: La Triada ADM/INF/TR y la Ontologia BIEN](#2-modelo-de-conocimiento)
3. [Diagnostico del Pipeline Actual: Que se Pierde](#3-diagnostico-del-pipeline-actual)
4. [Arquitectura v2: Pipeline Tripartito](#4-arquitectura-v2)
5. [Estrategia de Seleccion Inteligente por Tipo Documental](#5-estrategia-de-seleccion-inteligente)
6. [Las 8 Fases del Pipeline v2](#6-las-8-fases-del-pipeline-v2)
7. [Mapeo Ontologico: Repositorio Fisico → Clases BIEN](#7-mapeo-ontologico)
8. [Colecciones Milvus: Arquitectura de 6 Colecciones](#8-colecciones-milvus)
9. [Manejo de Contratos sin Estructura Estandar](#9-contratos-sin-estructura-estandar)
10. [Integracion con Modelos Frontier para Documentos Ancla](#10-integracion-modelos-frontier)
11. [Configuracion y Parametros](#11-configuracion-y-parametros)
12. [Plan de Ejecucion y Cronograma](#12-plan-de-ejecucion)
13. [Evaluacion de Calidad: Metricas y Banco de Preguntas](#13-evaluacion-de-calidad)
14. [Riesgos y Mitigaciones](#14-riesgos-y-mitigaciones)

---

## 1. Motivacion: Del Sesgo Geocientífico a la Completitud Contractual {#1-motivacion}

### 1.1 El Problema

El pipeline v1 fue disenado con un sesgo exclusivamente geocientífico:

```
Score de Valor Informacional v1:
  -3 pts  acta, factura, poliza, certificado, contrato, convenio
  -2 pts  Directorio ADMIN/ o Legal/
```

**Consecuencia directa:** De los ~31,093 PDFs evaluados, **22,195 (71.4%) fueron excluidos**, incluyendo documentos que la ontologia BIEN del agente energetico identifica como **criticos** para la trazabilidad contractual:

| Tipo de Documento Excluido | Clase BIEN | Valor Real para el BIEN |
|----------------------------|------------|------------------------|
| Minuta del contrato | `anh:Contract` | **Critico** — define obligaciones, area, operador |
| Otrosi / Adicion | `anh:Addendum` | **Critico** — modifica clausulas vigentes |
| Resolucion de adjudicacion | `anh:Resolution` | **Alto** — acto administrativo habilitante |
| Terminos de referencia | `anh:AnnexDocument` | **Alto** — alcance tecnico del contrato |
| Acta de liquidacion | `anh:TerminationAct` | **Alto** — cierre formal |
| Informe de cumplimiento | `bien:TechnicalReport` | **Alto** — progreso vs obligaciones |

### 1.2 El Impacto en el Nemotron-49B

Sin informacion contractual, el modelo NIM local **no puede responder** preguntas como:

- "¿Cuales son las obligaciones del contratista en el contrato 097_2005?"
- "¿Que otrosies modificaron el contrato 203_2012?"
- "¿Quien es el operador actual del contrato 014_2010 y hubo cesiones?"
- "¿Que contratos de cartografia geologica estan en fase de cierre?"
- "¿Cual es el area contractual del bloque asociado al contrato 097?"

Estas preguntas representan el **nucleo del mandato del BIEN** como agente energetico: gobernanza y trazabilidad de los activos de informacion contractual.

### 1.3 Objetivo de la v2

Transformar el pipeline de un sistema **mono-dimensional** (solo geocientífico) a un sistema **tripartito** que ingeste y relacione los tres ejes documentales de cada contrato:

```
CONTRATO
├── ADM/ → Informacion Administrativa y Contractual
│     → Coleccion: docs_contractual (NUEVA)
│     → Ontologia: Contract, Addendum, Resolution, LegalInstrument...
│
├── INF/ → Informacion Tecnica de Hidrocarburos y Geociencias
│     → Colecciones: docs_content + docs_visual_interpretation (existentes)
│     → Ontologia: TechnicalReport, SeismicSurvey, Well, MapProduct...
│
└── TR/  → Terminos de Referencia y Documentacion Contractual-Tecnica
      → Coleccion: docs_contractual_tr (NUEVA)
      → Ontologia: AnnexDocument, StudyProject, DocumentSet...
```

---

## 2. Modelo de Conocimiento: La Triada ADM/INF/TR y la Ontologia BIEN {#2-modelo-de-conocimiento}

### 2.1 Estructura Real del Repositorio

Los contratos de la ANH siguen una estructura organizacional con tres pilares. A partir del analisis de los contratos 097_2005, 203_2012 y 014_2010 en:

```
/mnt/FDATA/F-DATA-PDF/F-DATA-UNIFICADO/RepositorioGG/Contratos VT/
```

Se confirma que los tres tienen la estructura ADM/INF/TR, pero con variaciones significativas:

#### Contrato 097_2005 (UTKPITALGEO — Cartografia Geologica)

```
ORGANIZADO_097_2005_CT_ANH_UTKPITALGEO/
├── ADM/                          ← 32 documentos .content.md
│   ├── 1-Contrato/               ← Minuta, otrosi (suscripcion/ejecucion)
│   ├── 2-Balances/               ← Informes cumplimiento (ejecucion)
│   ├── 3-Comunicaciones/         ← Correspondencia (bajo valor)
│   └── 4-Paz y Salvo/            ← Acta liquidacion (cierre)
├── INF/                          ← 216 documentos .content.md
│   ├── 1-Informe Final de Procesamiento/
│   ├── 2-Informe Final de Procesamiento e Interpretacion/
│   ├── 10-Procesamiento Adicional/
│   ├── 11-Auditoria Ambiental/
│   ├── 13-Lineas Sismicas/
│   └── [subdirectorios numericos con PDFs individuales]
└── TR/                           ← 1 documento .content.md
    └── EPIS315-1150.PDF.*        ← Terminos de referencia
```

#### Contrato 203_2012 (UTEXPLORASUR — Cartografia Geologica)

```
ORGANIZADO_203_2012_CT_ANH_UTEXPLORASUR/
├── ADM/                          ← Estructura minima
│   └── 1-Contrato/               ← Solo nucleo contractual
├── INF/                          ← Rica en informes tecnicos
│   ├── 10-Esquemas/
│   ├── 11-Perfiles Gravimetria/
│   ├── 12-Informe Final de Gasometria/
│   ├── 13-Informe Final Geologia Lineas Sismicas/
│   └── 14-Informe Final Gravimetria y Magnetometria/
└── TR/                           ← 3 documentos de terminos de referencia
    └── EPIS315-{4400,4460,4579}.PDF.*
```

#### Contrato 014_2010 (EAFIT — Investigacion)

```
ORGANIZADO_014_2010_CVI_ANH_EAFIT/
├── ADM/                          ← Estructura completa (9 subcarpetas)
│   ├── 1-Estudio de Mercado/          ← Pre-contractual
│   ├── 2-Viabilidad Juridica/         ← Pre-contractual
│   ├── 3-Eset/                        ← Pre-contractual
│   ├── 4-Contrato/                    ← Suscripcion
│   ├── 5-Designacion de Supervisor/   ← Ejecucion
│   ├── 6-Informe de Supervision/      ← Ejecucion
│   ├── 7-Balances/                    ← Ejecucion
│   ├── 8-Paz y Salvo/                 ← Cierre
│   └── 9-Acta de Liquidacion/         ← Cierre
├── INF/                          ← Registros electricos de pozos
│   ├── 10-Registros Electricos_Pozo Sogamoso-1/
│   ├── 11-Registros Electricos_Pozo Tasco-1/
│   └── [18+ pozos con registros electricos]
└── TR/                           ← 1 documento
    └── EPIS053-1287.txt.*
```

### 2.2 Variabilidad de la Estructura

| Aspecto | 097_2005 | 203_2012 | 014_2010 |
|---------|----------|----------|----------|
| Subcarpetas ADM/ | 4 | 1 | 9 |
| Docs ADM (content.md) | 32 | pocos | muchos |
| Profundidad INF/ | Alta (216 docs) | Alta | Alta (20+ pozos) |
| Docs TR/ | 1 | 3 | 1 |
| Numeracion ADM/ | 1-4 | 1 | 1-9 |
| Nombres subcarpetas | Distintos | Minimos | Estandar ANH |

**Hallazgo clave:** No existe una estructura unica. El pipeline v2 debe ser **adaptativo** a variaciones en:
- Numero y nombres de subcarpetas ADM/
- Presencia o ausencia de ADM/, INF/ y/o TR/
- Estructura flat (sin subcarpetas) vs jerarquica

### 2.3 Mapeo a la Ontologia BIEN

La ontologia BIEN (Anexo 11 + version mejorada) define las siguientes clases relevantes para la triada:

```
BIEN → Triada ADM/INF/TR

ADM/ se mapea a:
  bien:Contract                    ← Minuta, contrato principal
  bien:AdministrativeDocument      ← Documentos administrativos genericos
  anh:Addendum                     ← Otrosies, adiciones
  anh:Resolution                   ← Resoluciones ANH
  anh:AssignmentAct                ← Cesiones de derechos
  anh:ExtensionAct                 ← Prorrogas
  anh:TerminationAct               ← Actas de terminacion/liquidacion
  anh:MinutesDocument              ← Actas de inicio, seguimiento, cierre
  anh:PolicyDocument               ← Polizas y garantias
  anh:ContractDocument             ← Documentos soporte genericos

INF/ se mapea a:
  bien:TechnicalReport             ← Informes finales, interpretaciones
  bien:SeismicSurvey               ← Levantamientos sismicos
  bien:Well / bien:Wellbore        ← Pozos y ramas
  bien:WellLog                     ← Registros electricos
  bien:MapProduct                  ← Mapas y productos cartograficos
  bien:CoreSample / SampleAnalysis ← Muestras y analisis
  anh:SeismicInterpretation        ← Interpretaciones sismicas
  anh:PotentialFieldSurvey         ← Gravimetria, magnetometria

TR/ se mapea a:
  anh:AnnexDocument                ← Terminos de referencia, pliegos
  bien:StudyProject                ← Proyecto de estudio asociado
  bien:DocumentSet                 ← Conjunto documental de referencia
  anh:ContractDocument             ← Documentos soporte del contrato
```

### 2.4 Propiedades Ontologicas Clave para Metadata del RAG

De `BIEN_Ontologia_Semantica_Contrato_Mejorada.ttl`:

| Propiedad | Tipo | Uso en Metadata RAG |
|-----------|------|---------------------|
| `anh:contractNumber` | string | `contract_id` en manifiesto |
| `anh:hasContractType` | → ContractType | `contract_type` (CT, CTI, CVM, CVD) |
| `anh:hasOperator` | → Operator | `operator` extraido del nombre de carpeta |
| `anh:grantedByAuthority` | → Authority | Siempre "ANH" |
| `anh:hasContractPhase` | → ContractPhase | Fase del ciclo de vida |
| `anh:hasContractStatus` | → ContractStatus | Vigente, terminado, etc. |
| `anh:hasContractDocument` | → ContractDocument | Vinculo documento ↔ contrato |
| `anh:supportedByLegalInstrument` | → LegalInstrument | Resoluciones, otrosies |
| `anh:hasContractArea` | → ContractArea | Area/bloque asociado |
| `anh:overlapsBasin` | → Basin | Cuenca geologica |

Del `Anexo 11 – BIEN ANH.ttl` (ontologia base):

| Clase | Propiedades Relevantes |
|-------|----------------------|
| `bien:AdministrativeDocument` | docid, contractid, title, doctype, date, filerefs |
| `bien:TechnicalReport` | reportid, contractid, studyid, title, domaintopic, author, date |
| `bien:StudyProject` | studyid, contractid, title, summary, startdate, enddate |
| `bien:DocumentSet` | setid, contractid, title, description, documentids |

---

## 3. Diagnostico del Pipeline Actual: Que se Pierde {#3-diagnostico-del-pipeline-actual}

### 3.1 Cobertura Actual vs Requerida

```
Pipeline v1 — Estado actual:
                                    ┌──────────────────────┐
  31,093 PDFs ──► Scoring dual ──► │  CAPTURADOS (28.6%)   │
  evaluados       (Info + Vision)   │  7,324 docs_content   │
                                    │  1,574 vision_cand.   │
                                    ├──────────────────────┤
                                    │  EXCLUIDOS (71.4%)    │ ← PROBLEMA
                                    │  22,195 PDFs          │
                                    │  Incluye: minutas,    │
                                    │  otrosies, TdR, actas │
                                    │  resoluciones, etc.   │
                                    └──────────────────────┘

Pipeline v2 — Proyeccion:
                                    ┌──────────────────────┐
  31,093 PDFs ──► Scoring triple ─► │  GEOCIENTÍFICO (28.6%)│
  evaluados       (Info + Vision    │  7,324 docs_content   │
                    + Contractual)  │  1,574 vision_cand.   │
                                    ├──────────────────────┤
                                    │  CONTRACTUAL (~15%)   │ ← NUEVO
                                    │  ~4,000-5,000 PDFs    │
                                    │  ADM/ + TR/ de valor  │
                                    ├──────────────────────┤
                                    │  EXCLUIDOS (~56%)     │
                                    │  ~17,000 PDFs         │
                                    │  Facturas, formatos,  │
                                    │  correspondencia      │
                                    └──────────────────────┘
```

### 3.2 Brecha por Tipo de Pregunta

| Tipo de Pregunta | v1 (actual) | v2 (proyectado) |
|------------------|:-----------:|:---------------:|
| Tecnico-geocientífico (INF/) | 79.56% | 79.56% (sin cambio) |
| Visual (mapas, figuras) | 52.3% → ~85% | ~85% (sin cambio) |
| **Obligaciones contractuales** | **0%** | **~75-85%** |
| **Trazabilidad (otrosies, cesiones)** | **0%** | **~80-90%** |
| **Gobernanza (estado, fases)** | **0%** | **~70-80%** |
| **Cruce tecnico-administrativo** | **~20%** | **~65-75%** |

---

## 4. Arquitectura v2: Pipeline Tripartito {#4-arquitectura-v2}

### 4.1 Diagrama de Alto Nivel

```
REPOSITORIO DE CONTRATOS
/mnt/RepositorioGG/Contratos VT/ ─ PDFs originales
/mnt/FDATA/F-DATA-PDF/F-DATA-UNIFICADO/ ─ Derivados (.content.md, .metadata.json)

                    ┌──────────────────────────────────────────────┐
                    │            PIPELINE v2 TRIPARTITO             │
                    │                                              │
 ┌───────────┐     │  ┌─────────────┐   ┌─────────────────────┐  │
 │ CONTRATO  │     │  │  FASE 0     │   │  FASE 1             │  │
 │ XXXX_YYYY │────►│  │  Detectar   │──►│  Clasificar:        │  │
 │           │     │  │  estructura │   │  - Dominio (8 tipos)│  │
 │ ├─ ADM/   │     │  │  ADM/INF/TR│   │  - Fase contractual │  │
 │ ├─ INF/   │     │  │  o flat    │   │  - Tier (1 o 2)     │  │
 │ └─ TR/    │     │  └─────────────┘   └─────────────────────┘  │
 └───────────┘     │         │                    │                │
                    │         ▼                    ▼                │
                    │  ┌──────────────────────────────────────┐    │
                    │  │           FASE 2: SCORING TRIPLE      │    │
                    │  │                                       │    │
                    │  │  Score 1: Valor Informacional (0-15)  │    │
                    │  │  Score 2: Vision Score (0-12)         │    │
                    │  │  Score 3: Valor Contractual (0-12)    │    │
                    │  │                                       │    │
                    │  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ │    │
                    │  │  │GEOCIENT.│ │ VISUAL  │ │CONTRACT.│ │    │
                    │  │  │Info >= 4│ │Vis >= 5 │ │Cont >= 3│ │    │
                    │  │  │Vis < 5  │ │Info >= 4│ │         │ │    │
                    │  │  └────┬────┘ └────┬────┘ └────┬────┘ │    │
                    │  └───────┼───────────┼──────────┼───────┘    │
                    │          ▼           ▼          ▼            │
                    │  ┌──────────┐ ┌──────────┐ ┌──────────┐     │
                    │  │ FASE 3   │ │ FASE 4   │ │ FASE 3b  │     │
                    │  │ Staging  │ │ VLLM     │ │ Staging  │     │
                    │  │ Texto OCR│ │ Vision   │ │ Contract │     │
                    │  └────┬─────┘ └────┬─────┘ └────┬─────┘     │
                    │       ▼            ▼            ▼            │
                    │  ┌──────────┐ ┌──────────┐ ┌──────────┐     │
                    │  │docs_     │ │docs_vis_ │ │docs_     │     │
                    │  │content   │ │interp.   │ │contract. │     │
                    │  └────┬─────┘ └────┬─────┘ └────┬─────┘     │
                    │       └────────────┼────────────┘            │
                    │                    ▼                          │
                    │            ┌──────────────┐                  │
                    │            │   MILVUS     │                  │
                    │            │  6 colecciones│                  │
                    │            └──────┬───────┘                  │
                    │                   ▼                          │
                    │            ┌──────────────┐                  │
                    │            │ Nemotron-49B │                  │
                    │            │ NIM RAG :8081│                  │
                    │            └──────────────┘                  │
                    └──────────────────────────────────────────────┘
```

### 4.2 Flujo de Datos por Tipo Documental

| Origen | Tipo | Pipeline | Coleccion Destino | Modelo |
|--------|------|----------|-------------------|--------|
| INF/ | Texto tecnico (.content.md) | generate_staging.py | `docs_content` | OCR existente |
| INF/ | Figuras, mapas (PDF visual) | Pipeline VLLM 6 fases | `docs_visual_interpretation` | Qwen3-VL:235b |
| INF/ | Well logs (.las) | generate_staging.py | `well_logs` | Parser LAS |
| INF/ | GIS metadata (.shp, .prj) | generate_staging.py | `gis_metadata` | Parser GIS |
| ADM/ | Documentos contractuales | **Pipeline contractual (NUEVO)** | **`docs_contractual`** | OCR + clasificacion |
| ADM/ | Minutas con tablas/mapas | **Pipeline VLLM contractual (NUEVO)** | **`docs_contractual`** | VLLM + prompt contractual |
| TR/ | Terminos de referencia | **Pipeline TR (NUEVO)** | **`docs_contractual_tr`** | OCR + clasificacion |

---

## 5. Estrategia de Seleccion Inteligente por Tipo Documental {#5-estrategia-de-seleccion-inteligente}

### 5.1 Principio: No Todo Merece Ingesta

De los documentos en ADM/, no todos aportan valor al RAG. La estrategia v2 aplica un **scoring contractual** que filtra:

#### Documentos ADM/ de ALTO VALOR (ingestar siempre)

| Documento | Clase BIEN | Score | Justificacion |
|-----------|------------|:-----:|---------------|
| Minuta del contrato | `Contract` | 12 | Define objeto, partes, obligaciones, area |
| Otrosi / Adicion | `Addendum` | 11 | Modifica clausulas vigentes |
| Resolucion adjudicacion | `Resolution` | 10 | Acto habilitante |
| Terminos de referencia | `AnnexDocument` | 9 | Alcance tecnico y obligaciones |
| Acta de liquidacion | `TerminationAct` | 9 | Cierre formal |
| Cesion de derechos | `AssignmentAct` | 9 | Cambio de operador |
| Prorroga | `ExtensionAct` | 9 | Extension de vigencia |
| Informe de cumplimiento | `ContractDocument` | 7 | Progreso vs obligaciones |

#### Documentos ADM/ de VALOR MEDIO (ingestar selectivamente)

| Documento | Clase BIEN | Score | Justificacion |
|-----------|------------|:-----:|---------------|
| Acta de inicio | `MinutesDocument` | 5 | Fecha efectiva, compromisos |
| Estudio de conveniencia | `ContractDocument` | 5 | Justificacion del contrato |
| Evaluacion tecnica ESET | `ContractDocument` | 5 | Criterios de seleccion |
| Concepto juridico | `LegalInstrument` | 4 | Marco legal |
| Actas de seguimiento | `MinutesDocument` | 4 | Decisiones intermedias |

#### Documentos ADM/ de BAJO VALOR (excluir)

| Documento | Score | Justificacion |
|-----------|:-----:|---------------|
| Facturas, recibos | -2 | Sin valor semantico |
| Formatos vacios | -2 | Sin contenido |
| Correspondencia interna | -1 | Ruido para el RAG |
| Caratulas, indices | -1 | Redundantes |
| Memorandos internos | 0 | Bajo valor informacional |

### 5.2 Scoring Contractual Detallado

```
VALOR CONTRACTUAL (0-12+)
─────────────────────────

1. Ubicacion en carpeta ADM/:
   +5 pts  Subcarpeta "Contrato" o "4-Contrato" (nucleo contractual)
   +4 pts  Subcarpeta "Paz y Salvo" o "Liquidacion" (cierre)
   +3 pts  Subcarpetas pre-contractuales (Estudio, Eset, Viabilidad)
   +3 pts  Subcarpeta "Balance" o "Informe" (ejecucion)
   +2 pts  Carpeta ADM/ generica (sin subcarpeta reconocida)

2. Keywords de documento nuclear (+5):
   minuta, contrato_principal, convenio_marco, acuerdo,
   objeto_contractual, clausula, obligacion

3. Keywords juridico-legales (+4):
   otrosi, adicion, cesion, prorroga, suspension,
   terminacion, liquidacion, resolucion, adjudicacion

4. Keywords de soporte (+2):
   acta_inicio, acta_cierre, informe_cumplimiento,
   informe_ejecucion, balance_ejecucion, seguimiento

5. Keywords de bajo valor (-2):
   factura, recibo, formato_vacio, caratula,
   indice, tabla_contenido, memorando_interno

6. Bonificacion por clase ontologica detectada (+1):
   Si el documento se mapea a una clase BIEN formal
```

### 5.3 Documentos TR/ — Terminos de Referencia

Los documentos en TR/ son siempre de **alto valor** para el BIEN:

- Definen el **alcance tecnico** del contrato
- Especifican **obligaciones** del contratista
- Detallan **entregables** esperados
- Establecen **cronogramas** y fases de ejecucion

**Estrategia:** Ingestar **todos** los documentos TR/ con score base de 8 (alto).

### 5.4 Decision de Scoring Triple

```
PARA CADA PDF:

  SI info_value >= 4 Y vision_score >= 5:
      → Pipeline VLLM → docs_visual_interpretation
      (Documento tecnico con figuras — ya cubierto en v1)

  SINO SI info_value >= 4 Y vision_score < 5:
      → Pipeline texto OCR → docs_content
      (Documento tecnico solo texto — ya cubierto en v1)

  SINO SI contract_value >= 3 Y ontology_class != null:
      → Pipeline contractual → docs_contractual
      (NUEVO: Documento administrativo/contractual con valor)

  SINO SI en_directorio_TR:
      → Pipeline TR → docs_contractual_tr
      (NUEVO: Terminos de referencia — siempre valor alto)

  SINO:
      → EXCLUIR (factura, formato vacio, correspondencia)
```

---

## 6. Las 8 Fases del Pipeline v2 {#6-las-8-fases-del-pipeline-v2}

### Vista General

| Fase | Nombre | Script | Nuevo en v2 |
|:----:|--------|--------|:-----------:|
| 0 | Deteccion de estructura | `detect_contract_structure.py` | **SI** |
| 1 | Clasificacion de contratos | `classify_contracts.py` (modificado) | Parcial |
| 2 | Scoring triple y seleccion | `find_key_pdfs.py` (modificado) | Parcial |
| 3 | Staging texto (INF/) | `generate_staging.py` (existente) | No |
| 3b | Staging contractual (ADM/+TR/) | `generate_contractual_staging.py` | **SI** |
| 4 | VLLM visual (INF/ seleccionados) | `interpret_with_ollama_vllm.py` (existente) | No |
| 4b | VLLM contractual (ADM/ con tablas) | `interpret_with_ollama_vllm.py` (+ prompts) | Parcial |
| 5 | Normalizacion de manifiestos | `prepare_manifests_v2.py` | **SI** |
| 6 | Ingesta a Milvus (6 colecciones) | `ingest_from_manifest.py` (modificado) | Parcial |
| 7 | Generacion de documentos ancla | `generate_anchor_docs.py` | **SI** |

---

### Fase 0: Deteccion de Estructura del Contrato (NUEVA)

**Script:** `detect_contract_structure.py` (nuevo)
**Proposito:** Identificar que estructura tiene cada contrato antes de clasificar.

**Logica:**

```python
def detect_structure(contract_path):
    """Detecta si el contrato tiene estructura ADM/INF/TR o es flat."""
    result = {
        "has_adm": os.path.isdir(os.path.join(contract_path, "ADM")),
        "has_inf": os.path.isdir(os.path.join(contract_path, "INF")),
        "has_tr": os.path.isdir(os.path.join(contract_path, "TR")),
        "structure_type": "unknown",  # standard | partial | flat
        "adm_subfolders": [],
        "inf_subfolders": [],
        "tr_doc_count": 0,
    }

    if result["has_adm"] and result["has_inf"]:
        result["structure_type"] = "standard"
    elif result["has_adm"] or result["has_inf"]:
        result["structure_type"] = "partial"
    else:
        result["structure_type"] = "flat"

    # Escanear subcarpetas ADM/ si existen
    if result["has_adm"]:
        adm_path = os.path.join(contract_path, "ADM")
        result["adm_subfolders"] = sorted(os.listdir(adm_path))
        # Mapear a fases del ciclo de vida
        result["lifecycle_phases"] = map_subfolders_to_lifecycle(
            result["adm_subfolders"]
        )

    return result
```

**Mapeo adaptativo de subcarpetas:**

```python
# Las subcarpetas ADM/ NO son uniformes. Mapeo por patrones:
LIFECYCLE_PATTERNS = {
    "pre_contractual": [
        r"estudio.*conveniencia", r"estudio.*mercado", r"estudio.*previo",
        r"viabilidad", r"eset", r"evaluacion.*tecnica",
        r"terminos.*referencia", r"pliego"
    ],
    "suscripcion": [
        r"contrato", r"minuta", r"adjudicacion",
        r"designacion.*supervisor"
    ],
    "ejecucion": [
        r"balance", r"informe.*cumplimiento", r"informe.*supervision",
        r"seguimiento", r"comunicacion", r"correspondencia",
        r"otrosi", r"adicion", r"cesion", r"prorroga"
    ],
    "cierre": [
        r"paz.*salvo", r"liquidacion", r"terminacion",
        r"acta.*final", r"cierre"
    ]
}

def map_subfolders_to_lifecycle(subfolders):
    """Mapea subcarpetas de ADM/ a fases del ciclo contractual."""
    mapping = {}
    for sf in subfolders:
        sf_lower = sf.lower()
        # Intentar numero primero: "1-Contrato" → extraer "Contrato"
        name_part = re.sub(r'^\d+-\s*', '', sf_lower)
        matched = False
        for phase, patterns in LIFECYCLE_PATTERNS.items():
            for pat in patterns:
                if re.search(pat, name_part):
                    mapping[sf] = phase
                    matched = True
                    break
            if matched:
                break
        if not matched:
            mapping[sf] = "ejecucion"  # Default conservador
    return mapping
```

**Salida:** `logs/contract_structures_{timestamp}.json`

---

### Fase 1: Clasificacion de Contratos (Modificada)

**Script:** `classify_contracts.py` (modificado)
**Cambios:**

1. **Agregar clasificacion por fase contractual** basada en la estructura ADM/
2. **Extraer metadatos ontologicos** del nombre de carpeta:

```python
# Patron: ORGANIZADO_{number}_{year}_{type}_{authority}_{operator}
CONTRACT_TYPE_MAP = {
    "CT":   "anh:E_P_Contract",              # Contrato E&P
    "CTI":  "anh:TechnicalEvaluationContract", # Investigacion
    "CVD":  "anh:Agreement",                  # Convenio Delegacion
    "CVM":  "anh:Agreement",                  # Convenio Marco
    "CVID": "anh:Agreement",                  # Convenio Interadmin.
    "CVI":  "anh:Agreement",                  # Convenio Investigacion
    "CGIP": "anh:SpecialContract",            # Contrato Gestion Info.
    "CTD":  "anh:SpecialContract",            # Contrato Delegacion
}
```

3. **Contar documentos por tipo (ADM/INF/TR)** para estadisticas

**Salida ampliada:**

```json
{
  "contract_id": "097_2005",
  "contract_type": "CT",
  "contract_type_ontology": "anh:E_P_Contract",
  "authority": "ANH",
  "operator": "UTKPITALGEO",
  "domain": "geological_mapping",
  "tier": 2,
  "structure_type": "standard",
  "adm_doc_count": 32,
  "inf_doc_count": 216,
  "tr_doc_count": 1,
  "lifecycle_phases_detected": [
    "suscripcion",
    "ejecucion",
    "cierre"
  ]
}
```

---

### Fase 2: Scoring Triple y Seleccion (Modificada)

**Script:** `find_key_pdfs.py` (modificado)
**Cambio principal:** Agregar tercer eje `contract_value` al scoring.

**Nuevo dataclass:**

```python
@dataclass
class PDFScore:
    path: str
    informational_value: int     # Score 1 (existente)
    vision_score: int            # Score 2 (existente)
    contract_value: int          # Score 3 (NUEVO)
    ontology_class: Optional[str]  # NUEVO: Contract, Addendum, etc.
    contract_lifecycle: Optional[str]  # NUEVO: pre_contractual, etc.
    source_dir_type: str         # NUEVO: "ADM", "INF", "TR", "flat"
    combined_score: int          # info + vision (existente)
    triple_score: int            # info + vision + contract (NUEVO)
    tier: str
    reasons: List[str]
```

**Clasificacion por nombre de archivo:**

```python
FILENAME_TO_ONTOLOGY_CLASS = {
    # Nuclear
    r"minuta|contrato_principal": "Contract",
    r"resolucion|acto_administrativo": "Resolution",
    # Ejecucion
    r"otrosi|adicion|modificacion": "Addendum",
    r"cesion|transferencia": "AssignmentAct",
    r"prorroga|extension": "ExtensionAct",
    r"suspension": "SuspensionAct",
    # Cierre
    r"terminacion|liquidacion|acta.*final": "TerminationAct",
    # Soporte
    r"poliza|garantia": "PolicyDocument",
    r"acta(?!.*liquidacion|.*final)": "MinutesDocument",
    r"terminos.*referencia|tdr|pliego": "AnnexDocument",
    r"informe.*cumplimiento|balance": "ContractDocument",
    r"viabilidad|concepto.*juridico": "LegalInstrument",
    r"evaluacion.*tecnica|eset": "ContractDocument",
}
```

**Nuevas salidas:**

```
logs/key_pdfs_by_contract_{ts}.csv          ← Existente + nuevas columnas
logs/contract_candidates_{ts}.csv            ← NUEVO: solo candidatos contractuales
logs/tr_candidates_{ts}.csv                  ← NUEVO: documentos TR/
logs/scoring_summary_{ts}.json               ← NUEVO: resumen estadistico
```

---

### Fase 3b: Staging Contractual (NUEVA)

**Script:** `generate_contractual_staging.py` (nuevo)
**Proposito:** Generar archivos de staging para documentos contractuales de ADM/ y TR/.

**Formato de staging contractual (.contractual.txt):**

```yaml
---
doc_type: docs_contractual
collection: docs_contractual
contract: "ORGANIZADO_097_2005_CT_ANH_UTKPITALGEO"
contract_id: "097_2005"
contract_type: "CT"
contract_type_ontology: "anh:E_P_Contract"
operator: "UTKPITALGEO"
authority: "ANH"
domain: "geological_mapping"
ontology_class: "Addendum"
contract_lifecycle: "ejecucion"
source_dir_type: "ADM"
source_subfolder: "4-Contrato"
source_path: "/mnt/FDATA/.../ADM/4-Contrato/Otrosi_1.pdf"
---

# Documento Contractual: Otrosi 1

## Tipo de Documento
Otrosí (Modificación contractual)

## Contrato Asociado
- Número: 097_2005
- Tipo: Contrato E&P
- Operador: UTKPITALGEO
- Autoridad: ANH

## Contenido
[Texto extraido del .content.md existente]
```

**Para documentos TR/ (.tr.txt):**

```yaml
---
doc_type: docs_contractual_tr
collection: docs_contractual_tr
contract_id: "097_2005"
ontology_class: "AnnexDocument"
contract_lifecycle: "pre_contractual"
source_dir_type: "TR"
---

# Terminos de Referencia — Contrato 097_2005

## Contenido
[Texto del .content.md]
```

**Fuente de datos:** Los archivos `.content.md` que ya existen en F-DATA-UNIFICADO. No se requiere nuevo OCR ni VLLM para la mayoria de estos documentos.

---

### Fase 4b: VLLM para Documentos Contractuales con Tablas (Opcional)

**Script:** `interpret_with_ollama_vllm.py` (modificado con nuevos prompts)
**Proposito:** Solo para documentos contractuales que contienen tablas, coordenadas o mapas de area.

**Criterio de activacion:**
- `ontology_class == "Contract"` (minutas con tablas de coordenadas)
- `ontology_class == "ContractDocument"` AND `"informe" in filename`
- Documentos con `vision_score >= 3` dentro de ADM/

**Prompt contractual especializado:**

```python
CONTRACT_SYSTEM_PROMPT = """Eres un experto en análisis contractual de
la Agencia Nacional de Hidrocarburos (ANH) de Colombia. Analiza este
documento del Banco de Información de Exploración y Producción (BIEN)
y extrae información estructurada siguiendo la ontología del BIEN."""

CONTRACT_USER_PROMPT = """Analiza esta página de un documento contractual
ANH y extrae información en formato JSON:

{
  "page": <número>,
  "document_type": "<minuta|otrosi|resolucion|acta|informe|tdr>",
  "ontology_class": "<Contract|Addendum|Resolution|TerminationAct|...>",
  "parties": [{"role": "<operador|contratista|autoridad>", "name": "..."}],
  "contract_object": "<descripción del objeto>",
  "obligations": ["<obligación 1>", ...],
  "area": {
    "name": "<nombre del área o bloque>",
    "block_code": "<código>",
    "size_km2": <número>,
    "coordinates": "<si aplica>",
    "basin": "<cuenca asociada>"
  },
  "dates": {
    "signature": "<fecha>",
    "start": "<fecha>",
    "end": "<fecha>",
    "extensions": ["<fecha prórroga 1>", ...]
  },
  "modifications": [
    {"type": "<otrosi|cesion|prorroga|suspension>", "description": "..."}
  ],
  "financial_values": [
    {"concept": "<concepto>", "amount": "<monto>", "currency": "<COP|USD>"}
  ],
  "status": "<vigente|terminado|suspendido|liquidado>",
  "extracted_facts": ["<hecho 1>", ...],
  "confidence": <0.0-1.0>
}"""
```

**Estimacion de volumen:** Solo ~5-10% de los documentos ADM/ necesitan VLLM (minutas con tablas, informes con graficas). El 90% restante se ingesta con OCR texto plano.

---

### Fase 5: Normalizacion de Manifiestos (Modificada)

**Script:** `prepare_manifests_v2.py` (nuevo, reemplaza al actual)

**Manifiestos generados:**

| Manifiesto | Coleccion | Columnas Nuevas |
|------------|-----------|-----------------|
| `docs_content_manifest.csv` | docs_content | Sin cambio |
| `docs_visual_interpretation_manifest.csv` | docs_visual_interpretation | Sin cambio |
| `gis_metadata_manifest.csv` | gis_metadata | Sin cambio |
| `well_logs_manifest.csv` | well_logs | Sin cambio |
| **`docs_contractual_manifest.csv`** | **docs_contractual** | ontology_class, contract_lifecycle, contract_type, operator |
| **`docs_contractual_tr_manifest.csv`** | **docs_contractual_tr** | ontology_class (siempre AnnexDocument) |

---

### Fase 6: Ingesta a Milvus (Modificada)

**Script:** `ingest_from_manifest.py` (modificado)
**Cambios:**

1. Crear colecciones `docs_contractual` y `docs_contractual_tr` si no existen
2. Metadata enriquecida con propiedades ontologicas BIEN:

```python
# Metadata para docs_contractual
custom_metadata = {
    "filename": fname,
    "metadata": {
        "contract_id": row["contract_id"],
        "domain": row["domain"],
        "contract_name": row["contract"],
        "contract_type": row["contract_type"],
        "contract_type_ontology": row["contract_type_ontology"],
        "operator": row["operator"],
        "ontology_class": row["ontology_class"],
        "contract_lifecycle": row["contract_lifecycle"],
        "source_dir_type": row["source_dir_type"],
    }
}
```

3. Parametros de chunking desde `config/domains.json`:

```json
{
  "contractual": {
    "chunk_size": 600,
    "chunk_overlap": 100
  }
}
```

---

### Fase 7: Generacion de Documentos Ancla (NUEVA)

**Script:** `generate_anchor_docs.py` (nuevo)
**Proposito:** Para cada contrato, generar un **documento-ancla** sintetico que integre ADM + INF + TR en un unico documento de referencia.

**Concepto:** El documento-ancla es una sintesis de alto nivel que el Nemotron-49B puede usar como "contexto experto" cuando responde preguntas sobre un contrato especifico.

**Entrada:** Los documentos ya ingestados (mas relevantes) de cada contrato:
- Top 1-2 documentos INF/ (informe final tecnico)
- Minuta del contrato (ADM/)
- Terminos de referencia (TR/)
- Otrosies relevantes (ADM/)

**Modelo sugerido para generacion:** Modelo frontier de alta capacidad:
- Claude Opus 4.6 (razonamiento profundo, contexto largo)
- GPT-5.4 Codex (alternativa)
- Gemini 3.1 (alternativa)

**Formato del documento-ancla:**

```yaml
---
doc_type: contract_anchor
collection: contract_anchors
contract_id: "097_2005"
generated_by: "claude-opus-4.6"
generated_at: "2026-03-XX"
source_documents:
  - "INF/2-Informe Final de Procesamiento e Interpretacion"
  - "ADM/1-Contrato/Minuta_097.pdf"
  - "TR/EPIS315-1150.PDF"
---

# Ficha de Conocimiento: Contrato 097_2005

## Identificacion
- **Contrato:** 097_2005
- **Tipo:** Contrato E&P (CT)
- **Operador:** UT KPITAL GEO (Union Temporal)
- **Autoridad:** ANH
- **Dominio:** Cartografia geologica
- **Area:** [nombre del bloque]
- **Cuenca:** [cuenca asociada]
- **Estado:** [vigente/terminado]

## Objeto Contractual
[Sintesis del objeto del contrato extraido de la minuta]

## Obligaciones Tecnicas Principales
1. [Obligacion 1 del TdR]
2. [Obligacion 2]
...

## Hallazgos Tecnicos Clave
[Sintesis del informe final tecnico INF/]
- Formaciones identificadas: ...
- Resultados sismicos: ...
- Anomalias gravimetricas: ...

## Cronologia del Contrato
- Suscripcion: [fecha]
- Inicio: [fecha]
- Otrosies: [lista]
- Terminacion: [fecha]

## Area Contractual
- Bloque: [codigo]
- Extension: [km2]
- Cuenca: [nombre]

## Preguntas Frecuentes (QA generado)
Q: ¿Cuales son las obligaciones del contratista en el contrato 097_2005?
A: [respuesta basada en TdR + minuta]

Q: ¿Que resultados tecnicos se obtuvieron?
A: [respuesta basada en informe final INF/]

Q: ¿Hubo modificaciones al contrato?
A: [respuesta basada en otrosies]
```

**Ingesta del ancla:** Se ingesta en una coleccion dedicada `contract_anchors` con chunking semantico por seccion (no por tamano fijo).

---

## 7. Mapeo Ontologico: Repositorio Fisico → Clases BIEN {#7-mapeo-ontologico}

### 7.1 Tabla Completa de Mapeo

| Carpeta Fisica | Subcarpeta | Tipo Documento | Clase BIEN (Mejorada) | Clase BIEN (Base Anexo 11) | Fase Ciclo Vida |
|---------------|------------|----------------|----------------------|----------------------------|-----------------|
| ADM/ | 1-Estudio de Conveniencia | TdR, Estudio previo | `anh:AnnexDocument`, `anh:ContractDocument` | `bien:AdministrativeDocument` | Pre-contractual |
| ADM/ | 2-Eset | Evaluacion tecnica | `anh:ContractDocument` | `bien:AdministrativeDocument` | Pre-contractual |
| ADM/ | 3-Viabilidad Juridica | Concepto juridico | `anh:LegalInstrument` | `bien:AdministrativeDocument` | Pre-contractual |
| ADM/ | 4-Contrato | Minuta | `anh:Contract` | `bien:Contract` | Suscripcion |
| ADM/ | 4-Contrato | Otrosi | `anh:Addendum` | `bien:AdministrativeDocument` | Ejecucion |
| ADM/ | 4-Contrato | Resolucion | `anh:Resolution` | `bien:AdministrativeDocument` | Suscripcion |
| ADM/ | 4-Contrato | Cesion | `anh:AssignmentAct` | `bien:AdministrativeDocument` | Ejecucion |
| ADM/ | 4-Contrato | Prorroga | `anh:ExtensionAct` | `bien:AdministrativeDocument` | Ejecucion |
| ADM/ | 4-Contrato | Poliza | `anh:PolicyDocument` | `bien:AdministrativeDocument` | Suscripcion |
| ADM/ | 5-Balance | Informe cumplimiento | `anh:ContractDocument` | `bien:AdministrativeDocument` | Ejecucion |
| ADM/ | 6-Paz y Salvo | Acta liquidacion | `anh:TerminationAct` | `bien:AdministrativeDocument` | Cierre |
| ADM/ | Supervision | Informe supervisor | `anh:ContractDocument` | `bien:AdministrativeDocument` | Ejecucion |
| INF/ | Informe Final | Informe tecnico | `anh:DrillingReport` o generico | `bien:TechnicalReport` | Ejecucion |
| INF/ | Lineas Sismicas | Datos sismicos | `anh:SeismicSurvey` | `bien:SeismicSurvey` | Ejecucion |
| INF/ | Registros Electricos | Well logs | `anh:Well` / `anh:Wellbore` | `bien:Well` / `bien:WellLog` | Ejecucion |
| INF/ | Mapas, Esquemas | Cartografia | `anh:MapProduct` | `bien:MapProduct` | Ejecucion |
| INF/ | Gravimetria | Campos potenciales | `anh:PotentialFieldSurvey` | `bien:PotentialFieldSurvey` | Ejecucion |
| TR/ | Terminos referencia | Pliego, TdR | `anh:AnnexDocument` | `bien:DocumentSet` | Pre-contractual |

### 7.2 Relaciones Ontologicas que se Preservan en Metadata

```
anh:Contract_097_2005
  ├── anh:hasContractType → anh:E_P_Contract
  ├── anh:hasOperator → anh:UTKPITALGEO
  ├── anh:grantedByAuthority → anh:ANH
  ├── anh:hasContractPhase → anh:ExplorationPhase
  │
  ├── anh:hasContractDocument → [cada doc ADM/ ingestado]
  │     ├── Minuta_097.pdf (ontology_class: Contract)
  │     ├── Otrosi_1.pdf (ontology_class: Addendum)
  │     └── Acta_Liquidacion.pdf (ontology_class: TerminationAct)
  │
  ├── anh:supportedByLegalInstrument → [resoluciones]
  │     └── Resolucion_Adjudicacion.pdf (ontology_class: Resolution)
  │
  └── anh:hasContractArea → [area/bloque]
        └── anh:overlapsBasin → [cuenca]
```

Estas relaciones se codifican en la **metadata** de cada chunk en Milvus, permitiendo:
- Filtrado por `contract_id` para preguntas sobre un contrato especifico
- Filtrado por `ontology_class` para buscar "todos los otrosies"
- Filtrado por `contract_lifecycle` para buscar "documentos de cierre"
- Cruce con colecciones INF/ por `contract_id` compartido

---

## 8. Colecciones Milvus: Arquitectura de 6 Colecciones {#8-colecciones-milvus}

### 8.1 Vista General

```
MILVUS — 6+1 Colecciones
─────────────────────────

EXISTENTES (v1):
  ┌─────────────────────────┐
  │ docs_content            │  ~7,324 docs  │ Texto OCR de INF/
  │ docs_visual_interpretation │ ~4,324 docs │ Vision VLLM de INF/
  │ gis_metadata            │  ~26 docs     │ Metadatos GIS
  │ well_logs               │  ~610 docs    │ Registros de pozo
  └─────────────────────────┘

NUEVAS (v2):
  ┌─────────────────────────┐
  │ docs_contractual        │  ~4,000-5,000 est. │ ADM/ contractual
  │ docs_contractual_tr     │  ~200-400 est.     │ TR/ terminos ref.
  └─────────────────────────┘

OPCIONAL (Fase 7):
  ┌─────────────────────────┐
  │ contract_anchors        │  ~320 est. (1/contrato) │ Fichas sintesis
  └─────────────────────────┘
```

### 8.2 Parametros por Coleccion

| Coleccion | chunk_size | chunk_overlap | embedding_dim | Metadata Clave |
|-----------|:---------:|:------------:|:------------:|----------------|
| docs_content | 512-700 (por dominio) | 80-120 | 2048 | contract_id, domain |
| docs_visual_interpretation | 700 | 120 | 2048 | contract_id, domain, confidence |
| gis_metadata | 512 | 80 | 2048 | contract_id |
| well_logs | 512 | 80 | 2048 | contract_id |
| **docs_contractual** | **600** | **100** | **2048** | contract_id, ontology_class, contract_lifecycle, operator |
| **docs_contractual_tr** | **600** | **100** | **2048** | contract_id, ontology_class |
| **contract_anchors** | **800** | **150** | **2048** | contract_id, generated_by |

### 8.3 Estrategia de Busqueda Multi-Coleccion

El RAG server debe buscar en **multiples colecciones** segun el tipo de pregunta:

| Tipo de Pregunta | Colecciones a Buscar | Peso |
|------------------|---------------------|------|
| Tecnico-geocientífico | docs_content, docs_visual_interpretation | 1.0 |
| Contractual-administrativo | docs_contractual, docs_contractual_tr | 1.0 |
| Cruce tecnico-contractual | **todas** | 1.0 |
| Sobre un contrato especifico | contract_anchors (primero), luego las demas | anchor: 1.5, resto: 1.0 |

---

## 9. Manejo de Contratos sin Estructura Estandar {#9-contratos-sin-estructura-estandar}

### 9.1 Tipos de Estructura Detectados

Del analisis de los 25 contratos:

| Tipo | Ejemplo | Estrategia |
|------|---------|-----------|
| **Standard (ADM/INF/TR)** | 097_2005, 203_2012, 014_2010 | Pipeline tripartito completo |
| **Partial (solo INF/ o solo ADM/)** | Algunos contratos | Procesar lo disponible |
| **Flat (sin subcarpetas)** | MULTICLIENTE_ABANICO_MAGDALENA | Clasificacion por nombre de archivo |
| **Inexistente (solo en RepositorioGG)** | BLOQUE_MORICHE, BLOQUE_PUT_6, SOL-3227 | Solo PDFs originales → VLLM |

### 9.2 Estrategia para Contratos Flat

Cuando no hay estructura ADM/INF/TR:

```python
def classify_flat_document(filename, path):
    """Para contratos sin estructura, clasificar por nombre de archivo."""
    fname_lower = filename.lower()

    # Intentar detectar tipo por nombre
    if any(kw in fname_lower for kw in ["contrato", "minuta", "otrosi"]):
        return "ADM", "Contract"
    elif any(kw in fname_lower for kw in ["informe", "report", "resultado"]):
        return "INF", "TechnicalReport"
    elif any(kw in fname_lower for kw in ["terminos", "tdr", "referencia"]):
        return "TR", "AnnexDocument"
    elif fname_lower.endswith(('.las', '.LAS')):
        return "INF", "WellLog"
    elif any(kw in fname_lower for kw in [".shp", ".prj", ".dbf"]):
        return "INF", "MapProduct"
    else:
        # Usar metadata.json si existe para clasificar
        return classify_by_metadata(path)
```

### 9.3 Estrategia para Contratos Solo en RepositorioGG

Algunos contratos solo existen como PDFs originales sin derivados procesados:

```
/mnt/RepositorioGG/Contratos VT/BLOQUE_MORICHE/  → 2 PDFs
/mnt/RepositorioGG/Contratos VT/BLOQUE_PUT_6/    → 1 PDF
/mnt/RepositorioGG/Contratos VT/SOL-3227/         → 4 PDFs
```

**Estrategia:**
1. Ejecutar OCR previo (PaddleOCR o pipeline existente) para generar .content.md
2. Clasificar resultado por nombre
3. Ingestar en la coleccion apropiada

---

## 10. Integracion con Modelos Frontier para Documentos Ancla {#10-integracion-modelos-frontier}

### 10.1 Concepto

En lugar de procesar TODOS los PDFs de un contrato con VLLM, la estrategia v2 propone:

1. **Seleccionar los documentos mas importantes** por contrato (top 2-4)
2. **Procesarlos con un modelo frontier** de alta capacidad
3. **Generar un documento-ancla** sintetico que condense el conocimiento del contrato

### 10.2 Seleccion de Documentos para el Ancla

Por cada contrato, seleccionar:

| Prioridad | Documento | Fuente | Justificacion |
|:---------:|-----------|--------|---------------|
| 1 | Informe final tecnico | INF/ | Mayor densidad de conocimiento tecnico |
| 2 | Minuta del contrato | ADM/ | Objeto, partes, obligaciones, area |
| 3 | Terminos de referencia | TR/ | Alcance y entregables |
| 4 | Otrosi mas reciente | ADM/ | Modificaciones vigentes |

### 10.3 Modelos Frontier Recomendados

| Modelo | Fortaleza | Uso Recomendado | Costo Estimado/doc |
|--------|-----------|-----------------|:------------------:|
| **Claude Opus 4.6** | Razonamiento profundo, contexto 200K tokens | Sintesis de documentos largos, QA generado | ~$0.15-0.30 |
| **GPT-5.4 Codex** | Estructuracion de datos, tablas | Extraccion de coordenadas, montos, fechas | ~$0.10-0.20 |
| **Gemini 3.1** | Multimodal nativo, ventana 2M tokens | Documentos con muchas figuras/mapas | ~$0.08-0.15 |

### 10.4 Costo-Beneficio del Enfoque Frontier

| Metrica | VLLM Masivo (v1) | Frontier Selectivo (v2) |
|---------|:-----------------:|:-----------------------:|
| Documentos procesados por contrato | ~12 (todos los vision candidates) | 2-4 (seleccionados) |
| Paginas procesadas por contrato | ~275 promedio | ~50-80 |
| Costo por contrato | ~$2.75 | ~$0.50-1.00 |
| Costo para 320 contratos | ~$880 | ~$160-320 |
| Tiempo para 320 contratos | ~15-20 dias | ~2-4 dias |
| Calidad de la sintesis | Extractiva (hechos sueltos) | **Sintetica (conocimiento integrado)** |

### 10.5 Impacto en la Calidad del RAG

La hipotesis es que un **documento-ancla sintetico** mejora mas la calidad del RAG que procesar muchos documentos de forma superficial, porque:

1. **Coherencia:** El ancla integra informacion de ADM+INF+TR en un solo contexto
2. **QA generado:** Las preguntas-respuesta pre-generadas mejoran la recuperacion semantica
3. **Densidad informacional:** Cada chunk del ancla es de alta calidad
4. **Filtrado preciso:** La metadata ontologica permite busqueda dirigida

**Proyeccion de mejora:**

| Tipo de Pregunta | v1 actual | v2 sin ancla | v2 con ancla |
|------------------|:---------:|:------------:|:------------:|
| Tecnico (INF/) | 79.56% | 79.56% | 82-85% |
| Visual (figuras) | ~85% | ~85% | ~87% |
| Contractual (ADM/) | 0% | 70-80% | **85-92%** |
| Cruce tecnico-admin | ~20% | 55-65% | **70-80%** |
| **Promedio ponderado** | **~52%** | **~70%** | **~80-85%** |

---

## 11. Configuracion y Parametros {#11-configuracion-y-parametros}

### 11.1 Nuevos Parametros en run_vllm_pipeline.sh

```bash
# Parametros v2 — Pipeline tripartito
export ENABLE_CONTRACTUAL_PIPELINE=true
export MIN_CONTRACT_VALUE=3          # Minimo score contractual para incluir
export CONTRACTUAL_CHUNK_SIZE=600
export CONTRACTUAL_CHUNK_OVERLAP=100

# Fase 7 — Documentos ancla
export ENABLE_ANCHOR_GENERATION=true
export ANCHOR_MODEL="claude-opus-4.6"  # o "gpt-5.4-codex" o "gemini-3.1"
export ANCHOR_TOP_DOCS=3              # Docs por contrato para el ancla
export ANCHOR_CHUNK_SIZE=800
export ANCHOR_CHUNK_OVERLAP=150

# Colecciones nuevas
export CONTRACTUAL_COLLECTION="docs_contractual"
export TR_COLLECTION="docs_contractual_tr"
export ANCHOR_COLLECTION="contract_anchors"
```

### 11.2 config/domains.json Actualizado

```json
{
  "seismic_acquisition":   { "chunk_size": 700, "chunk_overlap": 120 },
  "onshore_geophysics":    { "chunk_size": 512, "chunk_overlap": 80 },
  "terrestrial_geophysics":{ "chunk_size": 550, "chunk_overlap": 90 },
  "offshore_bathymetry":   { "chunk_size": 600, "chunk_overlap": 100 },
  "well_drilling":         { "chunk_size": 512, "chunk_overlap": 80 },
  "geological_mapping":    { "chunk_size": 600, "chunk_overlap": 100 },
  "geochemistry":          { "chunk_size": 512, "chunk_overlap": 80 },
  "generic":               { "chunk_size": 512, "chunk_overlap": 80 },
  "contractual":           { "chunk_size": 600, "chunk_overlap": 100 }
}
```

### 11.3 config/contract_keywords.json (Nuevo)

```json
{
  "high_value": {
    "keywords": ["minuta", "contrato_principal", "convenio", "acuerdo",
                 "objeto_contractual", "clausula", "obligacion"],
    "score": 5
  },
  "legal": {
    "keywords": ["otrosi", "adicion", "cesion", "prorroga", "suspension",
                 "terminacion", "liquidacion", "resolucion", "adjudicacion"],
    "score": 4
  },
  "support": {
    "keywords": ["acta_inicio", "acta_cierre", "informe_cumplimiento",
                 "informe_ejecucion", "balance", "seguimiento"],
    "score": 2
  },
  "low_value": {
    "keywords": ["factura", "recibo", "formato_vacio", "caratula",
                 "indice", "tabla_contenido", "memorando_interno"],
    "score": -2
  },
  "directory_values": {
    "4-contrato": 5, "contrato": 5,
    "6-paz y salvo": 4, "paz y salvo": 4, "liquidacion": 4,
    "1-estudio de conveniencia": 3, "estudio de mercado": 3,
    "2-eset": 3, "3-viabilidad juridica": 3, "viabilidad": 3,
    "5-balance": 3, "balance": 3, "informe": 3,
    "supervision": 2, "designacion": 2,
    "comunicacion": -1, "correspondencia": -1
  },
  "ontology_class_patterns": {
    "minuta|contrato_principal": "Contract",
    "resolucion|acto_administrativo": "Resolution",
    "otrosi|adicion|modificacion": "Addendum",
    "cesion|transferencia": "AssignmentAct",
    "prorroga|extension": "ExtensionAct",
    "suspension": "SuspensionAct",
    "terminacion|liquidacion|acta.*final": "TerminationAct",
    "poliza|garantia": "PolicyDocument",
    "acta(?!.*liquidacion|.*final)": "MinutesDocument",
    "terminos.*referencia|tdr|pliego": "AnnexDocument",
    "informe.*cumplimiento|balance": "ContractDocument",
    "viabilidad|concepto.*juridico": "LegalInstrument",
    "evaluacion.*tecnica|eset": "ContractDocument"
  }
}
```

---

## 12. Plan de Ejecucion y Cronograma {#12-plan-de-ejecucion}

### 12.1 Fases de Implementacion

| Etapa | Actividad | Entregable | Duracion Est. | Dependencia |
|:-----:|-----------|------------|:-------------:|:-----------:|
| **E1** | Crear `detect_contract_structure.py` | Deteccion de estructura por contrato | 1 dia | Ninguna |
| **E2** | Modificar `classify_contracts.py` | Clasificacion tripartita | 1 dia | E1 |
| **E3** | Modificar `find_key_pdfs.py` | Scoring triple | 2 dias | E2 |
| **E4** | Crear `generate_contractual_staging.py` | Staging ADM/ + TR/ | 2 dias | E3 |
| **E5** | Agregar prompts contractuales a VLLM | Interpretacion contractual | 1 dia | E3 |
| **E6** | Crear `prepare_manifests_v2.py` | Manifiestos 6 colecciones | 1 dia | E4, E5 |
| **E7** | Modificar `ingest_from_manifest.py` | Ingesta en 6 colecciones | 1 dia | E6 |
| **E8** | Crear `generate_anchor_docs.py` | Documentos ancla por contrato | 2 dias | E7 |
| **E9** | Crear `config/contract_keywords.json` | Configuracion de keywords | 0.5 dia | E3 |
| | | | | |
| **P1** | Piloto: 3 contratos (097, 203, 014) | Validacion end-to-end | 2 dias | E7 |
| **P2** | Evaluacion: 72 preguntas calibradas | Metricas de calidad A/B | 1 dia | P1 |
| **P3** | Ajustar umbrales y keywords | Optimizacion basada en resultados | 1 dia | P2 |
| | | | | |
| **R1** | Run completo: 25 contratos procesados | Ingesta contractual completa | 3-5 dias | P3 |
| **R2** | Run anclas: 25 documentos-ancla | Fichas de conocimiento | 1-2 dias | R1 |
| **R3** | Evaluacion final | Informe de mejora vs baseline | 1 dia | R2 |

### 12.2 Estimacion Total

| Concepto | Tiempo |
|----------|:------:|
| Desarrollo scripts (E1-E9) | ~8-10 dias |
| Piloto y validacion (P1-P3) | ~4 dias |
| Ejecucion completa (R1-R3) | ~5-8 dias |
| **Total** | **~17-22 dias** |

### 12.3 Piloto Recomendado

Ejecutar con los 3 contratos de referencia que tienen estructura completa ADM/INF/TR:

| Contrato | Dominio | Estructura ADM/ | Razon |
|----------|---------|-----------------|-------|
| 097_2005 | geological_mapping | 4 subcarpetas | Representativo, 32 docs ADM |
| 203_2012 | geological_mapping | 1 subcarpeta | Estructura minima |
| 014_2010 | generic (CVI) | 9 subcarpetas | Estructura mas completa |

---

## 13. Evaluacion de Calidad: Metricas y Banco de Preguntas {#13-evaluacion-de-calidad}

### 13.1 Banco de Preguntas Extendido

Al banco existente de 72 preguntas geocientificas, agregar preguntas contractuales:

#### Preguntas ADM/ (Obligaciones Contractuales)

| # | Pregunta | Contrato | Respuesta Esperada de |
|---|----------|----------|----------------------|
| C1 | ¿Cual es el objeto del contrato 097_2005? | 097_2005 | Minuta (ADM/1-Contrato/) |
| C2 | ¿Cuales son las obligaciones tecnicas del contratista en 097_2005? | 097_2005 | TdR (TR/) + Minuta |
| C3 | ¿Que otrosies modificaron el contrato 203_2012? | 203_2012 | ADM/1-Contrato/ |
| C4 | ¿Quien es el operador del contrato 014_2010? | 014_2010 | Minuta / metadata |
| C5 | ¿El contrato 097_2005 fue liquidado? ¿Cuando? | 097_2005 | ADM/4-Paz y Salvo/ |
| C6 | ¿Que tipo de contrato es el 014_2010 (E&P, CVI, etc.)? | 014_2010 | Metadata nombre carpeta |
| C7 | ¿Que area contractual esta asociada al contrato 097? | 097_2005 | Minuta + metadata |
| C8 | ¿Hubo cesiones de derechos en el contrato 203_2012? | 203_2012 | ADM/ |

#### Preguntas INF/ (Tecnicas — ya cubiertas por v1)

| # | Pregunta | Contrato | Fuente |
|---|----------|----------|--------|
| T1 | ¿Que formaciones se identificaron en el contrato 097? | 097_2005 | INF/Informe Final |
| T2 | ¿Que resultados arrojo la gravimetria del contrato 203? | 203_2012 | INF/14-Gravimetria |
| T3 | ¿Que registros electricos tiene el pozo Sogamoso-1? | 014_2010 | INF/10-Registros |

#### Preguntas de Cruce ADM + INF (lo nuevo)

| # | Pregunta | Contrato | Fuentes Cruzadas |
|---|----------|----------|-----------------|
| X1 | ¿El contratista cumplio con la obligacion de cartografia geologica del contrato 097? | 097_2005 | TdR (TR/) + Informe Final (INF/) + Balance (ADM/) |
| X2 | ¿Que entregables tecnicos requeria el contrato 014 y cuales se cumplieron? | 014_2010 | TdR + INF/ + ADM/6-Informe Supervision |
| X3 | ¿El area contractual del contrato 203 se superpone con alguna cuenca conocida? | 203_2012 | Minuta (ADM/) + Informe (INF/) |

### 13.2 Metricas de Evaluacion

| Metrica | Descripcion | Baseline v1 | Objetivo v2 |
|---------|-------------|:-----------:|:-----------:|
| ExpertScore | Precision de respuesta vs experto | 79.56% | 85%+ |
| ContractScore | Precision en preguntas contractuales | 0% | 80%+ |
| CrossScore | Precision en preguntas cruzadas ADM+INF | ~20% | 70%+ |
| VisionDelta | Mejora en preguntas visuales | +32.7% | +35%+ |
| CitationPrecision | Citas correctas a documentos fuente | ~70% | 80%+ |
| AnchorBoost | Mejora atribuible al documento-ancla | N/A | +5-10% |

---

## 14. Riesgos y Mitigaciones {#14-riesgos-y-mitigaciones}

| # | Riesgo | Probabilidad | Impacto | Mitigacion |
|---|--------|:----------:|:------:|-----------|
| R1 | Estructura ADM/ no uniforme entre contratos | **Alta** | Medio | Mapeo adaptativo por patrones regex (Fase 0), no por nombre exacto |
| R2 | Contratos sin ADM/ ni TR/ | Media | Bajo | Clasificacion por nombre de archivo (Sec. 9.2), funciona como v1 |
| R3 | .content.md de ADM/ de baja calidad (OCR ruidoso) | Media | Alto | Validar calidad OCR antes de ingestar; flag para re-OCR |
| R4 | Sobrecarga de Milvus con 2 colecciones nuevas | Baja | Medio | Monitorear memoria; colecciones contractuales son mas pequenas (~5K docs) |
| R5 | Nemotron-49B no entiende contexto juridico | Media | Alto | System prompt enriquecido con vocabulario contractual ANH; documentos-ancla como contexto |
| R6 | Costo de modelos frontier para anclas | Baja | Bajo | ~$160-320 para 320 contratos; ROI alto en calidad |
| R7 | Duplicados entre colecciones (un doc en ADM y tambien en contractual) | Media | Bajo | De-duplicacion por doc_id (hash MD5 del source_path) |
| R8 | TdR en TR/ muy cortos o vacios | Baja | Bajo | Umbral minimo de longitud (>500 chars) para ingestar |

---

## Resumen Ejecutivo

### Que cambia de v1 a v2

| Dimension | v1 | v2 |
|-----------|----|----|
| Ejes de scoring | 2 (Info + Vision) | **3 (Info + Vision + Contractual)** |
| Colecciones Milvus | 4 | **6+1** |
| Cobertura de PDFs | 28.6% | **~44%** |
| Tipos documentales | Solo geocientífico | **Geocientífico + Contractual + TdR** |
| Ontologia alineada | No | **Si (BIEN mejorada)** |
| Preguntas contractuales | 0% precision | **80%+ estimado** |
| Documentos ancla | No | **1 por contrato (modelo frontier)** |

### Que se mantiene de v1

- Pipeline VLLM visual de 6 fases para INF/ (sin cambio)
- Scoring de valor informacional y vision score (sin cambio)
- Colecciones existentes: docs_content, docs_visual_interpretation, gis_metadata, well_logs
- Scripts existentes funcionan sin modificacion para el pipeline geocientífico
- Integracion con Ollama Cloud y modelos Qwen3-VL

### Proximo Paso Inmediato

**Piloto con 3 contratos (097_2005, 203_2012, 014_2010):**
1. Implementar Fases 0 + 3b (deteccion de estructura + staging contractual)
2. Ingestar ADM/ y TR/ en nuevas colecciones
3. Evaluar con 8 preguntas contractuales (C1-C8)
4. Medir mejora vs baseline

Esto valida el concepto antes de escalar a los 320 contratos.
