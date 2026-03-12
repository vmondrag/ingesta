# Plan de Ingesta Multi-Agentes Especializados por Dominio

**Proyecto:** Banco de Información Energética (BIEN) — ANH
**Contrato BIEN:** 554 — Concurso de Méritos ANH-002-CM-2025
**Fecha:** 2026-02-16
**Servidor:** `serverbien` — 4× NVIDIA H100 NVL, 251 GiB RAM, 4.4 TB storage
**Base:** `/home/user/ingesta/`
**Fuente de datos:** `/mnt/FDATA/F-DATA-PDF/`

---

## 1. Resumen Ejecutivo

Este plan unifica la ingesta de los **26 directorios** listados en `LISTA_INGESTA_DIRECTORIOS.md` bajo una **arquitectura multi-agente especializada por dominio geocientífico**. Cada contrato se clasifica automáticamente en uno de **8 dominios**, y un agente especializado gestiona su ingesta con ontología NER, prompts calibrados y criterios de validación propios. El sistema completo cuenta con **10 agentes** (8 de dominio + 1 de correlación cross-dominio + 1 validador).

El plan se ejecuta en 3 fases:

1. **Fase Piloto** — 8 contratos diversificados (Sección 5)
2. **Fase Batch** — Los 26 directorios completos (Sección 8)
3. **Fase Evaluación** — Consultas RAG con scoring automático por dominio (Sección 9)

---

## 2. Inventario de Directorios y Estado Actual

### 2.1 Los 26 Directorios

| # | Directorio | Existe | *.content.md | *.metadata.json | GIS (shp) | Tamaño |
|---|-----------|--------|-------------|----------------|-----------|--------|
| 1 | ORGANIZADO_535_2018_CT_ANH_SANDER | SI | 53 | 53 | 6 | 9 MB |
| 2 | ORGANIZADO_440_2020_CTI_ANH_UPTC | SI | 2,844 | 2,844 | 52 | 570 MB |
| 3 | _(duplicado de #2)_ | — | — | — | — | — |
| 4 | ORGANIZADO_463_2021_CT_ANH_UPTC | SI | 787 | 787 | 0 | 130 MB |
| 5 | ORGANIZADO_481_2020_CVID_ANH_SGC_428_2020_CVM_ANH_SGC | SI | 189 | 189 | 0 | 40 MB |
| 6 | ORGANIZADO_035_2008_CT_ANH_CARSON | SI | 7,324 | 7,324 | 25 | 1.3 GB |
| 7 | ORGANIZADO_BASE_DE_DATOS_ASSET_DB_2013 | SI | 0 | 0 | 0 | 96 KB |
| 8 | ORGANIZADO_314_2015_CT_ANH_UTINTERV | SI | 0 | 0 | 0 | 96 KB |
| 9 | ORGANIZADO_074_2005_CT_ANH_CARSON | SI | 0 | 0 | 0 | 2.3 MB |
| 10 | ORGANIZADO_169_2012_CT_ANH_COGS | SI | 0 | 0 | 1 | 13 MB |
| 11 | GIS | NO | — | — | — | — |
| 12 | CBM | SI | 0 | 0 | 0 | 7.7 MB |
| 13 | ORGANIZADO_315_2012_CT_ANH_SUNGEMINI | NO | — | — | — | — |
| 14 | ORGANIZADO_2062057_2006_CTD_FONADE_C&CO... | NO | — | — | — | — |
| 15 | ORGANIZADO_014_2010_CVI_ANH_EAFIT | SI | 0 | 0 | 0 | 8 MB |
| 16 | ORGANIZADO_2072122_2007_CTD_FONADE_G2SEISMIC... | SI | 0 | 0 | 114 | 41 MB |
| 17 | ORGANIZADO_431_2020_CTI_ANH_UCALDAS | SI | 0 | 0 | 75 | 12 MB |
| 18 | ORGANIZADO_097_2005_CT_ANH_UTKPITALGEO | SI | 0 | 0 | 0 | 7 MB |
| 19 | ORGANIZADO_2101705_2010_CTD_FONADE_TMG... | SI | 0 | 0 | 0 | 27 MB |
| 20 | ORGANIZADO_086_2007_CTI_ANH_UNAL | SI | 0 | 0 | 102 | 226 MB |
| 21 | MULTICLIENTE_ABANICO_MAGDALENA | SI | 51 | 51 | 0 | 12 MB |
| 22 | ORGANIZADO_058_2013_CVM_ANH_ECOPETROL | SI | 0 | 0 | 0 | 3.4 MB |
| 23 | ORGANIZADO_203_2012_CT_ANH_UTEXPLORASUR | SI | 0 | 0 | 258 | 504 MB |
| 24 | ORGANIZADO_060_2005_CT_ANH_BGPCOL | SI | 8,509 | 8,509 | 0 | 1.1 GB |
| 25 | ORGANIZADO_214_2015_CT_ANH_LITHOSPERA | SI | 1,220 | 1,220 | 95 | 349 MB |
| 26 | ORGANIZADO_236_2021_CVID_ANH_SGC_428_2020_CVM_ANH_SGC | SI | 0 | 0 | 3 | 22 MB |

### 2.2 Totales Agregados

```
RESUMEN DE LOS 26 DIRECTORIOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Directorios existentes:          22 (3 no existen, 1 duplicado)
Directorios con *.content.md:    8  (Tier 1 — listos para ingesta)
Directorios sin *.content.md:   14  (Tier 2 — requieren preprocesamiento)

Total *.content.md:          23,821
Total *.metadata.json:       23,821
Total GIS (shp/shx/dbf/prj):   731
Total *.las / *.LAS:              0
Espacio total en disco:       ~4.4 GB
```

### 2.3 Dos Niveles de Madurez

**Tier 1 — Listos para Ingesta** (8 directorios, 23,821 pares content/metadata):
Tienen archivos `*.content.md` + `*.metadata.json` generados como pares 1:1.

| Directorio | Pares | Dominio Probable |
|-----------|-------|-----------------|
| ORGANIZADO_060_2005_CT_ANH_BGPCOL | 8,509 | Sísmica |
| ORGANIZADO_035_2008_CT_ANH_CARSON | 7,324 | Geofísica Aérea |
| ORGANIZADO_440_2020_CTI_ANH_UPTC | 2,844 | Cartografía/Geología |
| ORGANIZADO_214_2015_CT_ANH_LITHOSPERA | 1,220 | Cartografía/Geología |
| ORGANIZADO_463_2021_CT_ANH_UPTC | 787 | Cartografía/Geología |
| ORGANIZADO_481_2020_CVID_ANH_SGC... | 189 | Genérico (Convenio SGC) |
| ORGANIZADO_535_2018_CT_ANH_SANDER | 53 | Sísmica |
| MULTICLIENTE_ABANICO_MAGDALENA | 51 | Sísmica |

**Tier 2 — Requieren Preprocesamiento** (14 directorios):
Tienen archivos `.md` y `.json` con convenciones de nombrado distintas (`*_metadata.md`, `.md` planos). Necesitan normalización antes de ingestar.

---

## 3. Clasificación Automática por Dominio

### 3.1 Los 8 Dominios Geocientíficos

```
DOMINIOS DEL SISTEMA MULTI-AGENTE (8 AGENTES ESPECIALIZADOS)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
│  1. SÍSMICA          │  │  2. GEOFÍSICA AÉREA  │  │  3. GEOFÍSICA        │
│  2D/3D adquisición   │  │  Aerogravimetría     │  │  TERRESTRE           │
│  ~60 ctos (32%)      │  │  Aeromagnetometría   │  │  Gravimetría terrest.│
│  Keywords: sísmic,   │  │  ~15 ctos (8%)       │  │  Magnetotelúrica, EM │
│  seismic, 2D, 3D     │  │  Keywords: aerograv, │  │  ~5 ctos (3%)        │
│  Contractors: BGP,   │  │  aeromagn, airborne  │  │  Keywords: gravimetr │
│  GEOTEC, GEOKINETICS │  │  Contractors: CARSON, │  │  terrestre, magneto- │
│                      │  │  CGG                  │  │  telúric, resistivid,│
└──────────────────────┘  └──────────────────────┘  │  eléctric, IP, EM    │
                                                     │  Contractors:        │
┌──────────────────────┐  ┌──────────────────────┐  │  GEOPETROL           │
│  4. OFFSHORE         │  │  5. PERFORACIÓN      │  └──────────────────────┘
│  BATIMETRÍA          │  │  Pozos, registros    │
│  Multihaz, DIMAR     │  │  ~18 ctos (10%)      │  ┌──────────────────────┐
│  ~8 ctos (4%)        │  │  Keywords: pozo,     │  │  8. GENÉRICO         │
│  Keywords: batimetr, │  │  perforac, well      │  │  Convenios, admin    │
│  multihaz, offshore  │  │  Contractors:        │  │  ~33 ctos (17%)      │
│  Contractors: DIMAR  │  │  SCHLUMBERGER        │  │  Fallback si no      │
└──────────────────────┘  └──────────────────────┘  │  coincide ningún     │
                                                     │  dominio anterior    │
┌──────────────────────┐  ┌──────────────────────┐  └──────────────────────┘
│  6. CARTOGRAFÍA      │  │  7. GEOQUÍMICA       │
│  GEOLÓGICA           │  │  Biomarcadores       │
│  Geología de campo   │  │  ~10 ctos (5%)       │
│  ~35 ctos (19%)      │  │  Keywords: geoquím,  │
│  Keywords: cartograf,│  │  TOC, Ro, pirolisis  │
│  geológic, mapeo     │  │  Rock-Eval           │
│  Contractors: ANTEK, │  │  Contractors: ICP,   │
│  GEMS, INGEOMINAS    │  │  CORPOCALDAS         │
└──────────────────────┘  └──────────────────────┘
```

### 3.2 Clasificación de los 26 Directorios

Aplicando la estrategia de clasificación del `ContractClassifier` (prioridad: contratista → metadata → estructura → contenido → fallback):

| # | Directorio (nombre corto) | Dominio Asignado | Criterio de Clasificación |
|---|--------------------------|-----------------|--------------------------|
| 1 | 535_2018_SANDER | **Sísmica** | Contractor SANDER → sísmica |
| 2 | 440_2020_UPTC | **Cartografía/Geología** | Keywords en INF/: geológic, cartograf |
| 4 | 463_2021_UPTC | **Cartografía/Geología** | Keywords en INF/: geológic |
| 5 | 481_2020_SGC | **Genérico** | Convenio interinstitucional SGC |
| 6 | 035_2008_CARSON | **Geofísica Aérea** | Contractor CARSON + aerogravimetr |
| 7 | BASE_DATOS_ASSET_DB_2013 | **Genérico** | Base de datos, sin artefactos |
| 8 | 314_2015_UTINTERV | **Genérico** | Sin artefactos (2 archivos) |
| 9 | 074_2005_CARSON | **Geofísica Aérea** | Contractor CARSON |
| 10 | 169_2012_COGS | **Cartografía/Geología** | Contractor COGS → geología |
| 12 | CBM | **Perforación/Pozos** | CBM = Coal Bed Methane → pozos |
| 15 | 014_2010_EAFIT | **Genérico** | Convenio interinstitucional EAFIT |
| 16 | 2072122_G2SEISMIC | **Sísmica** | Contractor G2SEISMIC → sísmica |
| 17 | 431_2020_UCALDAS | **Cartografía/Geología** | Contractor UCALDAS → geología |
| 18 | 097_2005_UTKPITALGEO | **Cartografía/Geología** | Keywords: PITALGEO → geología |
| 19 | 2101705_FONADE_TMG | **Genérico** | Multi-disciplinario FONADE |
| 20 | 086_2007_UNAL | **Cartografía/Geología** | Contractor UNAL → investigación geológica |
| 21 | MULTICLIENTE_ABANICO_MAGDALENA | **Sísmica** | Keywords: multicliente, Magdalena |
| 22 | 058_2013_ECOPETROL | **Genérico** | Convenio marco Ecopetrol |
| 23 | 203_2012_UTEXPLORASUR | **Cartografía/Geología** | Keywords: EXPLORASUR → exploración |
| 24 | 060_2005_BGPCOL | **Sísmica** | Contractor BGP → sísmica |
| 25 | 214_2015_LITHOSPERA | **Cartografía/Geología** | Contractor LITHOSPERA → geología |
| 26 | 236_2021_SGC | **Genérico** | Convenio SGC |

### 3.3 Distribución por Dominio (26 Directorios)

```
DISTRIBUCIÓN POR DOMINIO — 22 DIRECTORIOS EXISTENTES (8 DOMINIOS)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Sísmica            ████████████████  4 ctos  (18%)   — 8,613 content.md
Geofísica Aérea    ████████          2 ctos  (9%)    — 7,324 content.md
Geofísica Terrest. (ninguno)         0 ctos  (0%)    —     0 content.md  *
Cartografía Geol.  ████████████████████████  8 ctos  (36%)  — 4,851 content.md
Perforación/Pozos  ████              1 cto   (5%)    —     0 content.md
Offshore Batimetr. (ninguno)         0 ctos  (0%)    —     0 content.md  *
Geoquímica         (ninguno)         0 ctos  (0%)    —     0 content.md  *
Genérico           ████████████████████████  7 ctos  (32%)  —   189 content.md
                                    ──────
                                    22 ctos

(*) Dominios activos en el universo de 189 contratos pero sin
    representación en los 26 directorios de esta lista de ingesta.
    Los agentes se implementan completos para escalar al batch de 189.
```

---

## 4. Tipos de Archivos y Colecciones por Dominio

### 4.1 Tipos de Contenido para Ingesta RAG

Cada contrato puede aportar hasta **4 tipos de contenido** al sistema RAG:

```
TIPOS DE CONTENIDO → COLECCIONES VECTORIALES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌─────────────────────┐     ┌──────────────────────────────┐
│ *.content.md        │────▶│ Colección: docs_content       │
│ Contenido textual   │     │ Chunk: 512 tokens, overlap 80 │
│ extraído de PDF/DOC │     │ Embedding: 2048 dim           │
└─────────────────────┘     └──────────────────────────────┘

┌─────────────────────┐     ┌──────────────────────────────┐
│ *.metadata.json     │────▶│ Colección: docs_metadata      │
│ 34+ campos: título, │     │ Usado para clasificación,     │
│ categoría, spatial  │     │ filtrado y enriquecimiento    │
└─────────────────────┘     └──────────────────────────────┘

┌─────────────────────┐     ┌──────────────────────────────┐
│ GIS/ *.md           │────▶│ Colección: gis_metadata       │
│ Descripción de      │     │ Metadatos de shapefiles,      │
│ shapefiles          │     │ coordenadas, capas            │
└─────────────────────┘     └──────────────────────────────┘

┌─────────────────────┐     ┌──────────────────────────────┐
│ *_metadata.md (LAS) │────▶│ Colección: well_logs          │
│ Metadatos de        │     │ Registros de pozo,            │
│ registros de pozo   │     │ curvas, intervalos            │
└─────────────────────┘     └──────────────────────────────┘
```

### 4.2 Estrategia de Colecciones Multi-Contrato

Para soportar los 26 directorios (y escalar a 189), se usa **colección global con metadata de contrato**:

```
ESTRATEGIA DE COLECCIONES
━━━━━━━━━━━━━━━━━━━━━━━━━

Opción adoptada: COLECCIONES GLOBALES + METADATA DE CONTRATO

Colecciones (4 globales):
  ├── docs_content      ← *.content.md de TODOS los contratos
  ├── docs_metadata     ← *.metadata.json de TODOS los contratos
  ├── gis_metadata      ← GIS .md de TODOS los contratos
  └── well_logs         ← *_metadata.md (LAS) de TODOS los contratos

Cada documento lleva metadata de filtrado:
  {
    "contract": "ORGANIZADO_035_2008_CT_ANH_CARSON",
    "contract_id": "035_2008",
    "domain": "onshore_geophysics",
    "doc_type": "docs_content",
    "source_rel_path": "INF/0352335/informe_final.content.md"
  }

Ventajas:
  - Solo 4 colecciones (no 4×26=104)
  - Consultas cross-contrato nativas
  - Filtrado por contract_id o domain en queries RAG
```

---

## 5. Plan Piloto — 8 Contratos Diversificados

### 5.1 Selección del Piloto

Del universo de 22 directorios existentes, se seleccionan **8 contratos** que cubren la máxima diversidad de dominios, tamaños y niveles de madurez:

| # | Contrato | Dominio | Tier | Archivos | Propósito de Prueba |
|---|----------|---------|------|---------|-------------------|
| P1 | ORGANIZADO_035_2008_CT_ANH_CARSON | Geofísica Aérea | 1 | 7,324 | **Baseline** — plan manual existente, comparar |
| P2 | ORGANIZADO_060_2005_CT_ANH_BGPCOL | Sísmica | 1 | 8,509 | Test dominio sísmica (mayor volumen) |
| P3 | ORGANIZADO_440_2020_CTI_ANH_UPTC | Cartografía | 1 | 2,844 | Test dominio cartografía (volumen medio) |
| P4 | ORGANIZADO_535_2018_CT_ANH_SANDER | Sísmica | 1 | 53 | Test sísmica (volumen bajo) |
| P5 | ORGANIZADO_214_2015_CT_ANH_LITHOSPERA | Cartografía | 1 | 1,220 | Test cartografía con GIS (95 shapefiles) |
| P6 | ORGANIZADO_481_2020_CVID_ANH_SGC... | Genérico | 1 | 189 | Test dominio genérico (convenio) |
| P7 | ORGANIZADO_086_2007_CTI_ANH_UNAL | Cartografía | 2 | 0 (Tier2) | Test Tier 2 — formato alternativo (*.md planos) |
| P8 | CBM | Perforación | 2 | 0 (Tier2) | Test Tier 2 — Coal Bed Methane, dominio pozos |

### 5.2 Criterios de Éxito del Piloto

```
CRITERIOS DE ÉXITO — PRUEBA PILOTO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. INGESTA EXITOSA:
   ✓ ≥ 95% de archivos content.md ingestados sin error (Tier 1)
   ✓ ≥ 90% de archivos GIS metadata ingestados sin error
   ✓ Clasificación de dominio correcta en 8/8 contratos

2. CALIDAD RAG:
   ✓ Contrato P1 (035_CARSON): scoring ≥ 70% en consultas
     avanzadas (20 preguntas, baseline manual existente)
   ✓ Contrato P2 (060_BGPCOL): scoring ≥ 50% en consultas
     básicas de dominio sísmica
   ✓ Consultas cross-contrato retornan resultados filtrados
     correctamente por contract_id

3. AGENTES ESPECIALIZADOS:
   ✓ Cada agente de dominio genera prompts coherentes con
     su ontología NER
   ✓ Criterios de validación específicos del dominio se
     cumplen en ≥ 80% de las respuestas
   ✓ Agente genérico maneja correctamente contratos sin
     dominio específico

4. RENDIMIENTO:
   ✓ Ingesta completa del piloto (8 contratos) en < 8 horas
   ✓ Sin errores OOM (Out of Memory) en GPU
   ✓ Logs de ingesta completos y parseables
```

### 5.3 Ejecución del Piloto — Paso a Paso

```
SECUENCIA DE EJECUCIÓN — PILOTO 8 CONTRATOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PASO 0: Verificación de Servicios
─────────────────────────────────
  $ curl -s 'http://localhost:8082/v1/health?check_dependencies=true'
  $ curl -s 'http://localhost:8081/v1/health?check_dependencies=true'
  → Ambos deben retornar {"status":"ok"}

PASO 1: Clasificación de Dominio
─────────────────────────────────
  Para cada contrato en piloto:
    1. Leer nombre del directorio → match con DOMAIN_KEYWORDS
    2. Leer *.metadata.json.title (si existen) → keywords
    3. Leer estructura INF/ → keywords en subdirectorios
    4. Asignar dominio → {seismic_acquisition, onshore_geophysics,
       terrestrial_geophysics, offshore_bathymetry, well_drilling,
       geological_mapping, geochemistry, generic}
  Output: piloto_clasificacion.json

PASO 2: Staging Multi-Contrato
──────────────────────────────
  Para cada contrato del piloto:
    $ python3 scripts/generate_staging.py \
        --base /mnt/FDATA/F-DATA-PDF/{DIRECTORIO} \
        --output /home/user/ingesta/staging/{contract_id}/ \
        --manifests /home/user/ingesta/manifests/{contract_id}/ \
        --contract-id {contract_id} \
        --domain {dominio_clasificado}

  Estructura resultante:
    staging/
      035_2008/
        gis_metadata/
        well_logs/
        docs_content/
      060_2005/
        docs_content/
      440_2020/
        gis_metadata/
        docs_content/
      ...
    manifests/
      035_2008/
        gis_metadata_manifest.csv
        well_logs_manifest.csv
        docs_content_manifest.csv
      060_2005/
        docs_content_manifest.csv
      ...

PASO 3: Creación de Colecciones Globales
────────────────────────────────────────
  POST http://localhost:8082/v1/collection
    {"collection_name": "docs_content", "embedding_dimension": 2048}
  POST http://localhost:8082/v1/collection
    {"collection_name": "gis_metadata", "embedding_dimension": 2048}
  POST http://localhost:8082/v1/collection
    {"collection_name": "well_logs", "embedding_dimension": 2048}

PASO 4: Ingesta Secuencial por Agente de Dominio
─────────────────────────────────────────────────
  Orden de ejecución (por agente):

  AGENTE GEOFÍSICA AÉREA:
    → P1: 035_2008_CARSON (7,324 docs + 25 GIS + well_logs)

  AGENTE SÍSMICA:
    → P2: 060_2005_BGPCOL (8,509 docs)
    → P4: 535_2018_SANDER (53 docs)
    → MULTICLIENTE (no está en piloto, pero si se incluye: 51 docs)

  AGENTE CARTOGRAFÍA:
    → P3: 440_2020_UPTC (2,844 docs + 52 GIS)
    → P5: 214_2015_LITHOSPERA (1,220 docs + 95 GIS)
    → P7: 086_2007_UNAL (Tier 2 — normalizar antes)

  AGENTE PERFORACIÓN:
    → P8: CBM (Tier 2 — normalizar antes)

  AGENTE GENÉRICO:
    → P6: 481_2020_SGC (189 docs)

  Para cada contrato del agente:
    $ python3 scripts/ingest_from_manifest.py \
        --manifest manifests/{contract_id}/{collection}_manifest.csv \
        --collection {collection} \
        --variant compact \
        --chunk-size 512 \
        --chunk-overlap 80 \
        --timeout-per-file 900

PASO 5: Evaluación por Dominio
─────────────────────────────
  AGENTE GEOFÍSICA AÉREA (P1 — 035_CARSON):
    → 20 preguntas avanzadas (nim_capacidades_avanzadas_20_035.txt)
    → 10 preguntas GIS/LAS (gis_las_10.txt)
    → Scoring automático contra baseline manual

  AGENTE SÍSMICA (P2 — 060_BGPCOL):
    → 10 preguntas calibradas para sísmica:
      - "¿Cuántos km de línea sísmica 2D adquirió BGP?"
      - "¿Qué tipo de fuente sísmica se utilizó?"
      - "¿Qué horizontes sísmicos fueron interpretados?"
      - "¿Cuál es el fold nominal del diseño de adquisición?"
      ...

  AGENTE CARTOGRAFÍA (P3 — 440_UPTC):
    → 10 preguntas calibradas para cartografía:
      - "¿Qué formaciones geológicas fueron cartografiadas?"
      - "¿A qué escala se realizó el mapeo geológico?"
      - "¿Qué ambientes de depósito fueron identificados?"
      ...

  AGENTE GENÉRICO (P6 — 481_SGC):
    → 5 preguntas genéricas:
      - "¿Cuál es el objeto del convenio con el SGC?"
      - "¿Qué productos técnicos se entregaron?"
      ...

PASO 6: Reporte del Piloto
──────────────────────────
  Output: logs/piloto_reporte_YYYYMMDD.md
  Contenido:
    - Tabla de resultados por contrato (éxito/fallo/duración)
    - Scores RAG por dominio
    - Comparación con baseline (035_CARSON)
    - Recomendaciones para batch completo
```

---

## 6. Arquitectura del Sistema Multi-Agente para Ingesta

### 6.1 Diagrama de Arquitectura

```
ARQUITECTURA MULTI-AGENTE — INGESTA RAG POR DOMINIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

╔═══════════════════════════════════════════════════════════════════╗
║  CAPA 0: ORQUESTADOR DE INGESTA (IngestaOrchestrator)            ║
║  ┌─────────────────────────────────────────────────────────────┐ ║
║  │ • Lee LISTA_INGESTA_DIRECTORIOS.md (26 directorios)        │ ║
║  │ • Verifica existencia y tier de cada directorio             │ ║
║  │ • Clasifica cada contrato → dominio (ContractClassifier)   │ ║
║  │ • Despacha a Agente de Dominio correcto                    │ ║
║  │ • Gestiona cola de prioridad: Tier1 primero, luego Tier2   │ ║
║  │ • Rate limiting: max 3 contratos en paralelo               │ ║
║  │ • Recopila métricas de ingesta y errores                   │ ║
║  └─────────────────────────────────────────────────────────────┘ ║
║             │ dispatch(contract, domain, tier)                    ║
║             ▼                                                     ║
╠═══════════════════════════════════════════════════════════════════╣
║  CAPA 1: AGENTES DE DOMINIO (8 implementados, 5 activos en 26c) ║
║                                                                   ║
║  Cada agente encapsula:                                           ║
║  ┌─────────────────────────────────────────────────────────────┐ ║
║  │ 1. SYSTEM PROMPT especializado (identidad geocientífica)    │ ║
║  │ 2. ONTOLOGÍA NER propia (etiquetas + relaciones)            │ ║
║  │ 3. STAGING RULES (qué archivos ingestar, cómo agrupar)     │ ║
║  │ 4. CHUNKING STRATEGY (chunk_size, overlap por dominio)      │ ║
║  │ 5. VALIDATION QUERIES (preguntas de test del dominio)       │ ║
║  │ 6. QUALITY THRESHOLDS (umbrales de scoring por dominio)     │ ║
║  └─────────────────────────────────────────────────────────────┘ ║
║                                                                   ║
║  ACTIVOS (5 con contratos asignados en esta lista):               ║
║  ┌──────────┐ ┌──────────┐ ┌──────────┐                         ║
║  │ AGENTE   │ │ AGENTE   │ │ AGENTE   │                         ║
║  │ SÍSMICA  │ │ GEOFÍSICA│ │ CARTOGR. │                         ║
║  │ 4 ctos   │ │ AÉREA    │ │ GEOLÓGICA│                         ║
║  │ 8,613 md │ │ 2 ctos   │ │ 8 ctos   │                         ║
║  │          │ │ 7,324 md │ │ 4,851 md │                         ║
║  └──────────┘ └──────────┘ └──────────┘                         ║
║  ┌──────────┐ ┌──────────┐                                      ║
║  │ AGENTE   │ │ AGENTE   │                                      ║
║  │ PERFORA. │ │ GENÉRICO │                                      ║
║  │ 1 cto    │ │ 7 ctos   │                                      ║
║  │ CBM      │ │ 189 md   │                                      ║
║  └──────────┘ └──────────┘                                      ║
║                                                                   ║
║  IMPLEMENTADOS (3 sin contratos en esta lista, listos p/ 189):   ║
║  ┌──────────┐ ┌──────────┐ ┌──────────┐                         ║
║  │ AGENTE   │ │ AGENTE   │ │ AGENTE   │                         ║
║  │ GEOFÍSICA│ │ OFFSHORE │ │ GEOQUÍM. │                         ║
║  │ TERRESTRE│ │ BATIMETR.│ │ ~10 ctos │                         ║
║  │ ~5 ctos  │ │ ~8 ctos  │ │ (189)    │                         ║
║  │ (189)    │ │ (189)    │ │          │                         ║
║  └──────────┘ └──────────┘ └──────────┘                         ║
║             │ ingesta_result per contract                        ║
║             ▼                                                     ║
╠═══════════════════════════════════════════════════════════════════╣
║  CAPA 2: AGENTE DE CORRELACIÓN CROSS-DOMINIO                     ║
║  ┌─────────────────────────────────────────────────────────────┐ ║
║  │ • Detecta contratos que comparten cuenca o área geográfica  │ ║
║  │ • Sísmica (BGPCOL) + Cartografía (UPTC) en misma cuenca    │ ║
║  │ • Geofísica (CARSON) + Cartografía (LITHOSPERA) en misma   │ ║
║  │   área → enriquecer metadata cross-contract                 │ ║
║  │ • Genera links entre colecciones para consultas integradas  │ ║
║  └─────────────────────────────────────────────────────────────┘ ║
║             │ enriched metadata                                  ║
║             ▼                                                     ║
╠═══════════════════════════════════════════════════════════════════╣
║  CAPA 3: AGENTE VALIDADOR DE INGESTA                              ║
║  ┌─────────────────────────────────────────────────────────────┐ ║
║  │ • Ejecuta consultas de validación POR DOMINIO (8 dominios)  │ ║
║  │ • Sísmica: ¿responde sobre km de línea, fold, horizontes?  │ ║
║  │ • Geof. Aérea: ¿responde sobre anomalías, basamento?       │ ║
║  │ • Geof. Terrestre: ¿responde sobre resistividad, IP, MT?   │ ║
║  │ • Cartografía: ¿responde sobre formaciones, espesores?     │ ║
║  │ • Offshore: ¿responde sobre geoformas, backscatter?        │ ║
║  │ • Perforación: ¿responde sobre TD, registros, formaciones? │ ║
║  │ • Geoquímica: ¿responde sobre TOC, Ro, kerógeno?           │ ║
║  │ • Si score < umbral del dominio → re-ingestar con ajustes  │ ║
║  │   (diferente chunk_size, include-json, etc.)                │ ║
║  └─────────────────────────────────────────────────────────────┘ ║
╚═══════════════════════════════════════════════════════════════════╝
```

### 6.2 Definición de los 8 Agentes de Dominio para Ingesta

#### 6.2.1 Agente SÍSMICA — Parámetros de Ingesta

```
AGENTE SÍSMICA — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: 060_BGPCOL, 535_SANDER, MULTICLIENTE_MAGDALENA,
                     2072122_G2SEISMIC

STAGING RULES:
  - Priorizar: INF/ > ADM/ > TR/
  - Archivos *.content.md → colección docs_content
  - Archivos GIS/*.md (si existen) → colección gis_metadata
  - Metadata header incluye: domain=seismic_acquisition

CHUNKING STRATEGY:
  - chunk_size: 700 tokens (sísmicos tienden a tener tablas largas)
  - chunk_overlap: 120 tokens (preservar contexto de parámetros)
  - Razón: informes sísmicos contienen tablas de parámetros de
    adquisición (fold, bin size, frecuencia) que no deben partirse

ONTOLOGÍA NER (16 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  SÍSMICAS: LINEA_SISMICA, PUNTO_TIRO, RECEPTOR, FUENTE_SISMICA,
            HORIZONTE, ATRIBUTO_SISMICO, VELOCIDAD_INTERVALO, REFLECTOR

VALIDATION QUERIES (10):
  1. "¿Cuántos km de línea sísmica se adquirieron en el contrato {contract}?"
  2. "¿Qué tipo de fuente sísmica se utilizó?"
  3. "¿Cuál fue el fold nominal del diseño?"
  4. "¿Qué horizontes sísmicos fueron interpretados?"
  5. "¿Qué fallas se identificaron en las secciones sísmicas?"
  6. "¿Cuál fue el rango de frecuencias procesado?"
  7. "¿En qué cuenca se realizó la adquisición?"
  8. "¿Cuál fue el bin size utilizado?"
  9. "¿Se realizó procesamiento PSTM o PSDM?"
  10. "¿Qué atributos sísmicos se calcularon?"

QUALITY THRESHOLD: score_total ≥ 50%
```

#### 6.2.2 Agente GEOFÍSICA AÉREA — Parámetros de Ingesta

```
AGENTE GEOFÍSICA AÉREA (Aerogravimetría/Aeromagnetometría) — INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: 035_CARSON, 074_CARSON
(Diferencia vs. Geof. Terrestre: este agente procesa datos AÉREOS —
 vuelos de aerogravimetría/aeromagnetometría; Terrestre procesa
 datos de SUPERFICIE — estaciones gravimétricas, perfiles eléctricos)

STAGING RULES:
  - Priorizar: INF/ (especialmente subcarpetas de interpretación)
  - *.content.md → docs_content
  - GIS/*.md → gis_metadata
  - *_metadata.md (LAS) → well_logs
  - Metadata header incluye: domain=onshore_geophysics

CHUNKING STRATEGY:
  - chunk_size: 512 tokens (estándar, calibrado con baseline)
  - chunk_overlap: 80 tokens
  - Razón: ya validado con plan manual de 035_CARSON

ONTOLOGÍA NER (13 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  GEOFÍSICA: ANOMALIA_BOUGUER, ANOMALIA_MAGNETICA,
             PROFUNDIDAD_BASAMENTO, GRILLA_VUELO, METODO_INVERSION

VALIDATION QUERIES (20):
  → Usa las 20 preguntas existentes de nim_capacidades_avanzadas_20_035.txt
  → Scoring contra baseline manual existente

QUALITY THRESHOLD: score_total ≥ 70% (baseline existente)
```

#### 6.2.3 Agente GEOFÍSICA TERRESTRE — Parámetros de Ingesta

```
AGENTE GEOFÍSICA TERRESTRE — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: (ninguno en lista de 26; ~5 en universo de 189)
Ejemplos 189: contratos con gravimetría terrestre, magnetotelúrica,
              métodos eléctricos (IP, resistividad, EM)

SYSTEM PROMPT:
  "Eres un geofísico de métodos potenciales y eléctricos del BIEN
  de la ANH Colombia. Tu especialidad es la adquisición, procesamiento
  e interpretación de datos gravimétricos terrestres, magnetométricos
  de superficie, y métodos eléctricos/electromagnéticos (resistividad,
  polarización inducida, magnetotelúrica, CSEM). Conoces en detalle:
  correcciones gravimétricas (aire libre, Bouguer, terreno, isostática),
  perfiles gravimétricos y magnéticos, tomografía eléctrica, secciones
  de resistividad, modelamiento 2D de anomalías, y la integración de
  métodos terrestres con datos de pozo y geología de superficie para
  la caracterización del subsuelo."

STAGING RULES:
  - Priorizar: INF/ (especialmente subcarpetas de geofísica terrestre)
  - *.content.md → docs_content
  - GIS/*.md → gis_metadata (mapas de anomalías)
  - Metadata header incluye: domain=terrestrial_geophysics

CHUNKING STRATEGY:
  - chunk_size: 550 tokens (perfiles y tablas de parámetros moderados)
  - chunk_overlap: 90 tokens
  - Razón: datos de estaciones gravimétricas y perfiles eléctricos
    requieren contexto moderado para preservar coordenadas y valores

ONTOLOGÍA NER (15 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  GEOFÍSICA TERRESTRE:
        ESTACION_GRAVIMETRICA, PERFIL_ELECTRICO, ANOMALIA_GRAVIMETRICA,
        RESISTIVIDAD, PROFUNDIDAD_INVESTIGACION, METODO_GEOFISICO,
        MODELO_INVERSION

RELACIONES ESPECÍFICAS:
  - ANOMALIA_GRAVIMETRICA ──INDICA──▶ ESTRUCTURA (alta/baja densidad)
  - RESISTIVIDAD ──CARACTERIZA──▶ LITOLOGIA (saturación fluidos)
  - PERFIL_ELECTRICO ──CRUZA──▶ ESTRUCTURA
  - ESTACION_GRAVIMETRICA ──CUBRE──▶ AREA_ESTUDIO
  - METODO_GEOFISICO ──PROFUNDIDAD──▶ PROFUNDIDAD_INVESTIGACION

VALIDATION QUERIES (8):
  1. "¿Qué método geofísico terrestre se empleó en {contract}?"
  2. "¿Cuántas estaciones gravimétricas se midieron?"
  3. "¿Qué correcciones gravimétricas se aplicaron?"
  4. "¿Qué anomalías gravimétricas o de resistividad se identificaron?"
  5. "¿Cuál es la profundidad de investigación del método?"
  6. "¿Qué estructuras del subsuelo se delinearon?"
  7. "¿Se realizó modelamiento 2D o inversión de datos?"
  8. "¿Se integraron los resultados con datos de pozo o sísmica?"

QUALITY THRESHOLD: score_total ≥ 50%
```

#### 6.2.4 Agente OFFSHORE BATIMETRÍA — Parámetros de Ingesta

```
AGENTE OFFSHORE BATIMETRÍA — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: (ninguno en lista de 26; ~8 en universo de 189)
Ejemplo base 189: ORGANIZADO_394_2021_CTI_ANH_DIMAR (plan manual existente)

SYSTEM PROMPT:
  "Eres un geólogo marino y geomorfólogo submarino del BIEN de la
  ANH Colombia. Tu especialidad es la interpretación de datos
  batimétricos multihaz, retrodispersión acústica (backscatter),
  y caracterización del relieve submarino en las cuencas offshore
  colombianas (Caribe y Pacífico). Conoces en detalle: geoformas
  submarinas (volcanes de lodo, diapiros, cañones submarinos,
  escarpes de falla, montañas submarinas), el Cinturón Deformado
  del Caribe Sur (CDCS), prismas de acreción, y la relación entre
  morfología del fondo marino e indicadores de potencial de HC."

STAGING RULES:
  - *.content.md → docs_content
  - GIS/*.md → gis_metadata (batimetría, polígonos offshore)
  - Metadata header incluye: domain=offshore_bathymetry

CHUNKING STRATEGY:
  - chunk_size: 600 tokens (descripciones de geoformas son extensas)
  - chunk_overlap: 100 tokens

ONTOLOGÍA NER (22 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  OFFSHORE: GEOFORMA_SUBMARINA, PROVINCIA_TECTONICA, CAMPO_OFFSHORE,
            BLOQUE_OFFSHORE, CUENCA_OFFSHORE, EMBARCACION,
            PARAMETRO_ACUSTICO, PROCESO_GEOLOGICO, VOLCAN_LODO,
            DIAPIRO, CANYON_SUBMARINO, ESCARPE_FALLA,
            MONTANA_SUBMARINA, TALUD_CONTINENTAL

VALIDATION QUERIES (8):
  1. "¿Qué equipo batimétrico se utilizó (marca, frecuencia kHz)?"
  2. "¿Qué geoformas submarinas se identificaron?"
  3. "¿Cuáles son los valores de backscatter reportados?"
  4. "¿Qué área en km² se cubrió?"
  5. "¿Qué embarcación realizó el levantamiento?"
  6. "¿Se identificaron volcanes de lodo o diapiros?"
  7. "¿Cuál es el contexto tectónico regional (CDCS, prisma)?"
  8. "¿Qué bloques offshore se cubrieron?"

QUALITY THRESHOLD: score_total ≥ 60% (plan manual de referencia disponible)
```

#### 6.2.5 Agente CARTOGRAFÍA GEOLÓGICA — Parámetros de Ingesta

```
AGENTE CARTOGRAFÍA GEOLÓGICA — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: 440_UPTC, 463_UPTC, 214_LITHOSPERA,
                     169_COGS, 431_UCALDAS, 097_UTKPITALGEO,
                     086_UNAL, 203_UTEXPLORASUR

STAGING RULES:
  - Priorizar: INF/ > ADM/
  - *.content.md → docs_content
  - GIS/*.md → gis_metadata (especialmente importante: 8 ctos con GIS)
  - Metadata header incluye: domain=geological_mapping

CHUNKING STRATEGY:
  - chunk_size: 600 tokens (descripciones estratigráficas son densas)
  - chunk_overlap: 100 tokens (preservar nombres de formaciones)
  - Razón: columnas estratigráficas y descripciones de afloramiento
    contienen secuencias de formaciones que deben mantenerse en contexto

ONTOLOGÍA NER (17 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  CARTOGR: SECCION_ESTRATIGRAFICA, AFLORAMIENTO, MUESTRA_ROCA,
           FOSSIL, AMBIENTE_DEPOSITO, PLANCHA_GEOLOGICA,
           ESPESOR_FORMACION, FACIES, DATACION

VALIDATION QUERIES (10):
  1. "¿Qué formaciones geológicas fueron cartografiadas en {contract}?"
  2. "¿A qué escala se realizó el mapeo geológico?"
  3. "¿Qué ambientes de depósito fueron identificados?"
  4. "¿Cuáles son los espesores medidos de las formaciones principales?"
  5. "¿Qué edades geológicas se asignaron a las formaciones?"
  6. "¿Qué estructuras geológicas se identificaron en campo?"
  7. "¿Se reportan fósiles? ¿De qué tipos?"
  8. "¿En qué planchas geológicas se trabajó?"
  9. "¿Qué relaciones estratigráficas se observaron (concordancias, discordancias)?"
  10. "¿Qué litologías predominan en el área de estudio?"

QUALITY THRESHOLD: score_total ≥ 50%
```

#### 6.2.6 Agente PERFORACIÓN / POZOS — Parámetros de Ingesta

```
AGENTE PERFORACIÓN — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: CBM (Coal Bed Methane)

STAGING RULES:
  - Priorizar: directorios con datos de pozos
  - *.md (planos, Tier 2) → normalizar a formato content.md
  - Metadata header incluye: domain=well_drilling

CHUNKING STRATEGY:
  - chunk_size: 512 tokens
  - chunk_overlap: 80 tokens

ONTOLOGÍA NER (18 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  POZOS: POZO, TOPE_FORMACION, REGISTRO_ELECTRICO,
         PROFUNDIDAD_TD, NUCLEO, FLUIDO, PRUEBA_PRODUCCION,
         ZONA_PRODUCTORA, CASING, LODO_PERFORACION

VALIDATION QUERIES (5):
  1. "¿Qué pozos CBM se perforaron?"
  2. "¿Cuáles son las profundidades totales (TD) de los pozos?"
  3. "¿Qué formaciones fueron penetradas?"
  4. "¿Qué registros eléctricos se corrieron?"
  5. "¿Se reportan resultados de producción de metano?"

QUALITY THRESHOLD: score_total ≥ 40% (datos Tier 2 limitados)
```

#### 6.2.7 Agente GEOQUÍMICA — Parámetros de Ingesta

```
AGENTE GEOQUÍMICA — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: (ninguno en lista de 26; ~10 en universo de 189)
Ejemplos 189: contratos con análisis geoquímicos, biomarcadores, Rock-Eval

SYSTEM PROMPT:
  "Eres un geoquímico orgánico e inorgánico del BIEN de la ANH
  Colombia. Tu especialidad es la evaluación de rocas fuente,
  madurez térmica, análisis de biomarcadores, pirólisis Rock-Eval,
  isótopos estables, y geoquímica de superficie (seeps, manaderos).
  Conoces en detalle: TOC (%), HI (mg HC/g TOC), OI, Tmax (°C),
  Ro (%), TAI, tipos de kerógeno (I, II, III), cromatografía de
  gases, CG-EM (biomarcadores), pristano/fitano, hopanos,
  esteranos, y correlación roca fuente-petróleo."

STAGING RULES:
  - *.content.md → docs_content
  - Metadata header incluye: domain=geochemistry

CHUNKING STRATEGY:
  - chunk_size: 512 tokens (estándar)
  - chunk_overlap: 80 tokens
  - Razón: tablas de análisis geoquímicos son generalmente cortas

ONTOLOGÍA NER (16 etiquetas):
  BASE: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
        ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR
  GEOQUÍM: ROCA_FUENTE, PARAMETRO_GEOQUIMICO, BIOMARCADOR,
           TIPO_KEROGENO, MADUREZ_TERMICA, MUESTRA_GEOQUIMICA,
           SEEP, FLUIDO_HC

VALIDATION QUERIES (6):
  1. "¿Qué formaciones fueron evaluadas como roca fuente en {contract}?"
  2. "¿Cuáles son los valores de TOC (%) reportados?"
  3. "¿Cuál es la madurez térmica (Ro, Tmax) de las formaciones?"
  4. "¿Qué tipo de kerógeno se identificó?"
  5. "¿Se realizaron análisis de biomarcadores?"
  6. "¿Qué método analítico se usó (Rock-Eval, CG, CG-EM)?"

QUALITY THRESHOLD: score_total ≥ 50%
```

#### 6.2.8 Agente GENÉRICO — Parámetros de Ingesta

```
AGENTE GENÉRICO — CONFIGURACIÓN DE INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Contratos asignados: 481_SGC, BASE_DATOS_ASSET, 314_UTINTERV,
                     014_EAFIT, 2101705_TMG, 058_ECOPETROL, 236_SGC

STAGING RULES:
  - Ingestar TODO lo disponible (no hay especialización)
  - *.content.md → docs_content (si existen)
  - *.md planos → normalizar y ingestar como docs_content
  - Metadata header incluye: domain=generic

CHUNKING STRATEGY:
  - chunk_size: 512 tokens (estándar)
  - chunk_overlap: 80 tokens

ONTOLOGÍA NER (14 etiquetas):
  BASE + genéricas: CUENCA, SUBCUENCA, FORMACION, EDAD_GEOLOGICA,
  ESTRUCTURA, LITOLOGIA, BLOQUE_GEOLOGICO, OPERADOR,
  METODO_ESTUDIO, AREA_ESTUDIO, RESULTADO,
  INSTITUCION, INVESTIGADOR, PUBLICACION

VALIDATION QUERIES (5):
  1. "¿Cuál es el objeto del contrato/convenio {contract}?"
  2. "¿Qué institución ejecutó el contrato?"
  3. "¿Qué productos técnicos se entregaron?"
  4. "¿En qué área geográfica se realizó el estudio?"
  5. "¿Qué tipo de datos aporta al BIEN?"

QUALITY THRESHOLD: score_total ≥ 30% (contratos con datos limitados)
```

---

## 7. Cambios Requeridos al Sistema Actual

### 7.1 Gaps Identificados en el Pipeline Actual

El pipeline actual (`generate_staging.py` + `ingest_from_manifest.py`) está diseñado para **un solo contrato** (035_CARSON). Para soportar multi-contrato con agentes de dominio:

```
GAPS Y CAMBIOS REQUERIDOS
━━━━━━━━━━━━━━━━━━━━━━━━━

┌────────────────────────────┬────────────────────────────────────────┐
│ GAP                        │ CAMBIO REQUERIDO                       │
├────────────────────────────┼────────────────────────────────────────┤
│ Path base hardcoded        │ Parametrizar --base por contrato       │
│ (035_CARSON)               │ Iterar sobre lista de directorios      │
├────────────────────────────┼────────────────────────────────────────┤
│ Colecciones fijas          │ Agregar metadata contract_id y domain  │
│ (sin contract_id)          │ en header YAML y custom_metadata API   │
├────────────────────────────┼────────────────────────────────────────┤
│ Sin clasificación de       │ Implementar ContractClassifier         │
│ dominio                    │ (keyword + contratista + estructura)   │
├────────────────────────────┼────────────────────────────────────────┤
│ Staging plano              │ Staging jerárquico por contract_id     │
│ (staging/docs_content/)    │ (staging/{contract_id}/docs_content/)  │
├────────────────────────────┼────────────────────────────────────────┤
│ Manifests planos           │ Manifests por contract_id              │
│ (manifests/*.csv)          │ (manifests/{contract_id}/*.csv)        │
├────────────────────────────┼────────────────────────────────────────┤
│ chunk_size fijo (512)      │ chunk_size parametrizado por dominio   │
│                            │ (sísmica: 700, cartografía: 600, etc.) │
├────────────────────────────┼────────────────────────────────────────┤
│ Solo Tier 1                │ Normalización de Tier 2                │
│ (*.content.md)             │ (*.md planos → content.md equivalente) │
├────────────────────────────┼────────────────────────────────────────┤
│ Sin validación post-       │ Consultas de validación por dominio    │
│ ingesta                    │ con scoring automático                 │
├────────────────────────────┼────────────────────────────────────────┤
│ Sin correlación cross-     │ Agente de correlación que detecta      │
│ contrato                   │ contratos en misma cuenca/área         │
└────────────────────────────┴────────────────────────────────────────┘
```

### 7.2 Scripts Nuevos / Modificados

```
MAPA DE SCRIPTS — ANTES vs. DESPUÉS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ANTES (single-contract):
  scripts/
    generate_staging.py          ← hardcoded 035_CARSON
    generate_staging.sh          ← wrapper simple
    ingest_from_manifest.py      ← 3 colecciones fijas
    run_ingesta_contenido_total.sh
    nohup_ingesta_total.sh

DESPUÉS (multi-agente):
  scripts/
    generate_staging.py          ← MODIFICAR: +--contract-id, +--domain
    generate_staging.sh          ← MODIFICAR: parametrizar
    ingest_from_manifest.py      ← MODIFICAR: +custom_metadata (contract, domain)
    run_ingesta_contenido_total.sh ← MODIFICAR: iterar por contrato
    nohup_ingesta_total.sh       ← MODIFICAR: aceptar lista de contratos
    ─── NUEVOS ───
    classify_contracts.py        ← Clasificador de dominio
    normalize_tier2.py           ← Normalizar Tier 2 → formato content.md
    orchestrate_multi.py         ← Orquestador multi-agente
    validate_ingesta.py          ← Validación post-ingesta por dominio
    run_piloto.sh                ← Ejecutar piloto de 8 contratos
```

### 7.3 Modificaciones Detalladas

#### generate_staging.py — Nuevos Parámetros

```python
# Parámetros nuevos:
parser.add_argument("--contract-id", type=str,
    help="Identificador del contrato (e.g., 035_2008)")
parser.add_argument("--domain", type=str,
    choices=["seismic_acquisition", "onshore_geophysics",
             "terrestrial_geophysics", "offshore_bathymetry",
             "well_drilling", "geological_mapping",
             "geochemistry", "generic"],
    help="Dominio geocientífico del contrato (8 dominios)")
parser.add_argument("--contracts-file", type=str,
    help="Archivo con lista de directorios (uno por línea)")

# Header YAML modificado:
---
doc_type: docs_content
collection: docs_content
contract: "ORGANIZADO_060_2005_CT_ANH_BGPCOL"
contract_id: "060_2005"
domain: "seismic_acquisition"
source_path: /mnt/FDATA/...
source_rel_path: INF/...
---
```

#### ingest_from_manifest.py — custom_metadata

```python
# Agregar al POST /v1/documents:
data = {
    "collection_name": collection,
    "blocking": False,
    "split_options": {
        "chunk_size": chunk_size,   # variable por dominio
        "chunk_overlap": chunk_overlap
    },
    "custom_metadata": [
        {"key": "contract_id", "value": contract_id},
        {"key": "domain", "value": domain},
        {"key": "contract_name", "value": contract_name}
    ],
    "generate_summary": False
}
```

---

## 8. Ejecución Batch — 26 Directorios Completos

### 8.1 Orden de Ejecución Post-Piloto

Una vez validado el piloto (Sección 5), el batch completo se ejecuta en este orden:

```
BATCH COMPLETO — ORDEN DE EJECUCIÓN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Fase A: Tier 1 — Contratos con *.content.md (8 contratos, ~20,977 docs)
──────────────────────────────────────────────────────────────────────
  Ya procesados en piloto. Verificar resultados. Re-ingestar si necesario.

Fase B: Tier 2 — Contratos con formatos alternativos (14 contratos)
──────────────────────────────────────────────────────────────────────
  1. Ejecutar normalize_tier2.py para cada directorio Tier 2
  2. Generar staging normalizado
  3. Ingestar por agente de dominio

  Orden por agente de dominio (8 agentes, 5 activos):
    Sísmica (1):            2072122_G2SEISMIC
    Geofísica Aérea (1):    074_CARSON
    Geofísica Terrestre:    (ninguno en esta lista)
    Offshore Batimetría:    (ninguno en esta lista)
    Cartografía Geol. (3):  169_COGS, 431_UCALDAS, 203_UTEXPLORASUR
    Perforación (1):        CBM
    Geoquímica:             (ninguno en esta lista)
    Genérico (8):           BASE_DATOS_ASSET, 314_UTINTERV, 014_EAFIT,
                            2101705_TMG, 058_ECOPETROL, 236_SGC,
                            086_UNAL (si falla como cartografía)

Fase C: Validación cross-dominio
──────────────────────────────────
  Ejecutar agente de correlación para detectar:
    - BGPCOL (sísmica) ↔ UPTC (cartografía) en misma cuenca
    - CARSON 035 ↔ CARSON 074 (mismo contratista, correlación temporal)
    - LITHOSPERA (cartografía) ↔ UCALDAS (cartografía) áreas adyacentes

Fase D: Reporte final
─────────────────────
  Output: logs/batch_reporte_final_YYYYMMDD.md
```

### 8.2 Estimaciones de Volumen

```
ESTIMACIÓN DE VOLUMEN — BATCH COMPLETO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                        Archivos    Chunks Est.   Tiempo Est.
Tier 1 docs_content:    20,977      ~104,885      ~6 horas
Tier 1 gis_metadata:       178      ~534          ~5 minutos
Tier 1 well_logs:          609      ~1,827        ~15 minutos
Tier 2 (normalizado):    ~5,000     ~25,000       ~3 horas
─────────────────────────────────────────────────────────────
TOTAL:                  ~26,764     ~132,246      ~10 horas

(Basado en rendimiento observado del contrato 035_CARSON)
```

---

## 9. Evaluación Post-Ingesta por Dominio

### 9.1 Banco de Preguntas por Agente

Cada agente de dominio tiene un banco de preguntas calibradas que se ejecutan automáticamente después de la ingesta:

| Agente | Preguntas | Fuente | Umbral Aprobación |
|--------|-----------|--------|-------------------|
| Sísmica | 10 | Nuevas, calibradas para parámetros sísmicos | 50% |
| Geofísica Aérea | 20 | nim_capacidades_avanzadas_20_035.txt (existente) | 70% |
| Geofísica Terrestre | 8 | Nuevas, calibradas para métodos potenciales/eléctricos | 50% |
| Offshore Batimetría | 8 | Nuevas, calibradas para geoformas y backscatter | 60% |
| Perforación | 5 | Nuevas, calibradas para datos de pozo | 40% |
| Cartografía Geológica | 10 | Nuevas, calibradas para mapeo geológico | 50% |
| Geoquímica | 6 | Nuevas, calibradas para roca fuente y madurez | 50% |
| Genérico | 5 | Nuevas, consultas genéricas sobre objeto/productos | 30% |

### 9.2 Métricas de Evaluación (por dominio)

```
MÉTRICAS AUTO-EVALUADAS POR DOMINIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Para cada pregunta:
  exactitud_auto      — % keywords del dominio encontradas en respuesta
  citas_auto          — número de citas/fragmentos referenciados
  cobertura_auto      — % de la respuesta soportada por citas
  riesgo_alucinacion  — % de la respuesta NO soportada
  completitud_auto    — % de sub-preguntas respondidas

Score total ponderado:
  score_total = 0.30 × exactitud + 0.25 × cobertura +
                0.20 × completitud + 0.15 × (1 - riesgo_alucinacion) +
                0.10 × min(citas/min_citas, 1.0)

Grados de calidad:
  A: score_total ≥ 80%  — Excelente
  B: score_total ≥ 60%  — Bueno
  C: score_total ≥ 40%  — Aceptable
  D: score_total < 40%  — Re-ingestar con ajustes
```

---

## 10. Cronograma de Implementación

```
CRONOGRAMA — IMPLEMENTACIÓN MULTI-AGENTE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SEMANA 1: Preparación e Infraestructura
─────────────────────────────────────────
  Día 1-2: Implementar classify_contracts.py
  Día 2-3: Modificar generate_staging.py (+contract-id, +domain)
  Día 3-4: Modificar ingest_from_manifest.py (+custom_metadata)
  Día 4-5: Implementar run_piloto.sh

SEMANA 2: Piloto
────────────────
  Día 1:   Ejecutar clasificación de los 8 contratos piloto
  Día 1:   Generar staging para los 6 contratos Tier 1
  Día 1-2: Ingestar 6 contratos Tier 1 (~20,000 docs)
  Día 3:   Ejecutar validación por dominio (preguntas RAG)
  Día 3:   Analizar resultados, ajustar chunk_size si necesario
  Día 4:   Implementar normalize_tier2.py
  Día 4-5: Ingestar 2 contratos Tier 2 del piloto (P7, P8)
  Día 5:   Reporte del piloto → decisión go/no-go para batch

SEMANA 3: Batch Completo
────────────────────────
  Día 1:   Normalizar todos los Tier 2 restantes (12 contratos)
  Día 1-2: Generar staging para los 14 contratos restantes
  Día 2-4: Ingestar batch completo (~6,000 docs Tier 2)
  Día 4-5: Ejecutar validación cross-dominio

SEMANA 4: Evaluación y Reporte
──────────────────────────────
  Día 1-2: Correlación cross-dominio (Agente Capa 2)
  Día 2-3: Validación completa por dominio (Agente Capa 3)
  Día 3-4: Re-ingesta de contratos con grado D
  Día 5:   Reporte final + métricas consolidadas
```

---

## 11. Estructura de Archivos del Proyecto (Post-Implementación)

```
/home/user/ingesta/
├── PLAN_Ingesta_Multiagentes_Especializados.md   ← ESTE ARCHIVO
├── LISTA_INGESTA_DIRECTORIOS.md
├── README.md
├── EJECUTA.md
│
├── scripts/
│   ├── generate_staging.py           ← MODIFICADO: multi-contrato
│   ├── generate_staging.sh           ← MODIFICADO: parametrizado
│   ├── ingest_from_manifest.py       ← MODIFICADO: +custom_metadata
│   ├── classify_contracts.py         ← NUEVO: clasificador de dominio
│   ├── normalize_tier2.py            ← NUEVO: normalización Tier 2
│   ├── orchestrate_multi.py          ← NUEVO: orquestador multi-agente
│   ├── validate_ingesta.py           ← NUEVO: validación por dominio
│   ├── run_piloto.sh                 ← NUEVO: ejecutar piloto
│   ├── run_batch_completo.sh         ← NUEVO: ejecutar batch
│   ├── consulta_nim_avanzadas_035.py ← EXISTENTE (baseline)
│   ├── consulta_gis_las_nim.py       ← EXISTENTE
│   └── nohup_ingesta_total.sh        ← MODIFICADO: multi-contrato
│
├── config/
│   ├── domains.json                  ← NUEVO: configuración de 8 dominios
│   ├── agents/                       ← NUEVO: configuración por agente (8)
│   │   ├── seismic.json
│   │   ├── airborne_geophysics.json
│   │   ├── terrestrial_geophysics.json
│   │   ├── offshore_bathymetry.json
│   │   ├── well_drilling.json
│   │   ├── geological_mapping.json
│   │   ├── geochemistry.json
│   │   └── generic.json
│   └── pilot_contracts.txt           ← NUEVO: lista de contratos piloto
│
├── staging/
│   ├── 035_2008/                     ← POR CONTRATO
│   │   ├── gis_metadata/
│   │   ├── well_logs/
│   │   └── docs_content/
│   ├── 060_2005/
│   │   └── docs_content/
│   ├── 440_2020/
│   │   ├── gis_metadata/
│   │   └── docs_content/
│   └── .../
│
├── manifests/
│   ├── 035_2008/
│   │   ├── gis_metadata_manifest.csv
│   │   ├── well_logs_manifest.csv
│   │   └── docs_content_manifest.csv
│   ├── 060_2005/
│   │   └── docs_content_manifest.csv
│   └── .../
│
├── questions/
│   ├── nim_capacidades_avanzadas_20_035.txt  ← EXISTENTE (baseline Geof. Aérea)
│   ├── gis_las_10.txt                        ← EXISTENTE
│   ├── seismic_validation_10.txt             ← NUEVO: 10 preguntas sísmica
│   ├── terrestrial_geophys_validation_8.txt  ← NUEVO: 8 preguntas geof. terrestre
│   ├── offshore_bathymetry_validation_8.txt  ← NUEVO: 8 preguntas offshore
│   ├── wells_validation_5.txt                ← NUEVO: 5 preguntas perforación
│   ├── cartography_validation_10.txt         ← NUEVO: 10 preguntas cartografía
│   ├── geochemistry_validation_6.txt         ← NUEVO: 6 preguntas geoquímica
│   └── generic_validation_5.txt              ← NUEVO: 5 preguntas genérico
│
└── logs/
    ├── piloto_clasificacion.json             ← NUEVO
    ├── piloto_reporte_YYYYMMDD.md            ← NUEVO
    ├── batch_reporte_final_YYYYMMDD.md       ← NUEVO
    └── {contract_id}/                        ← NUEVO: logs por contrato
        ├── staging_YYYYMMDD.log
        ├── ingesta_YYYYMMDD.csv
        └── validacion_YYYYMMDD.json
```

---

## 12. Riesgos y Mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|-------------|---------|------------|
| Tier 2 no normalizable (formato muy irregular) | Media | Alto | Inspección manual de los 3 directorios más grandes antes de automatizar |
| OOM en GPU con 26 contratos simultáneos | Baja | Alto | Rate limiting: max 1 contrato en ingesta a la vez, cola secuencial |
| Clasificación de dominio incorrecta | Media | Medio | Validación manual del piloto (8 contratos), ajuste de keywords |
| Chunk_size subóptimo por dominio | Media | Medio | Piloto prueba 3 configuraciones, selecciona la de mejor score |
| 3 directorios no existen | Cierta | Bajo | Excluir del batch, reportar como "no disponibles" |
| Directorios casi vacíos (ASSET_DB, UTINTERV) | Cierta | Bajo | Ingestar lo disponible, marcar como "datos insuficientes" |
| Tiempo de ingesta > estimado | Media | Medio | nohup + PID tracking, reanudación con --start-index |

---

## 13. Resumen de Decisiones Clave

| Decisión | Opción Elegida | Alternativa Descartada | Razón |
|----------|---------------|----------------------|-------|
| Estrategia de colecciones | Global + metadata filtro | Prefijo por contrato (104 colecciones) | Simplicidad, consultas cross-contrato |
| Clasificación de dominio | Rule-based (keywords + contratista) | LLM-based | Determinístico, auditable, sin costo GPU |
| Orden de ingesta | Tier 1 → Tier 2 por dominio | Todos simultáneos | Reducir riesgo, validar antes de normalizar |
| Agentes de dominio | 8 agentes (Sísmica, Geof. Aérea, Geof. Terrestre, Offshore, Perforación, Cartografía, Geoquímica, Genérico) | 7 agentes (sin Geof. Terrestre) | Alineado con Plan_Automatizacion §17.12 |
| Piloto | 8 contratos (5 dominios activos de 8) | 10 contratos (plan original) | Adaptado a los 26 directorios disponibles |
| Chunk_size | Variable por dominio | Fijo 512 para todos | Mejor calidad RAG según tipo de contenido |
