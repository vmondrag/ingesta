# PLAN DE INGESTA AVANZADO — BIEN ANH
# Estrategia Integral: Ingesta Masiva + Interpretacion de Imagenes con IA Cloud + Evaluacion Avanzada

**Proyecto:** Banco de Informacion Energetica Nacional (BIEN) — ANH Colombia
**Contrato BIEN:** 554 — Concurso de Meritos ANH-002-CM-2025
**Fecha:** 2026-02-18
**Version:** 1.0
**Autor:** Equipo Tecnico BIEN — Asistido por Claude Opus 4.6
**Servidor:** `serverbien` — 4x NVIDIA H100 NVL, 251 GiB RAM
**Base:** `/home/user/ingesta/`

---

## 0. CONTEXTO: REFLEXION SOBRE LAS ESTRATEGIAS EXISTENTES

### 0.1 Diagnostico del PLAN_Implementacion_Software_Multiagentes.md

El plan de implementacion (2026-02-17) plantea un enfoque de software por fases (Fase 0-6)
con 6 componentes nuevos y 5 a modificar. Su principal fortaleza es la **modularidad** y la
arquitectura hibrida local+cloud para LLM. Sin embargo, presenta las siguientes limitaciones
identificadas tras la ejecucion real del piloto:

| Aspecto | Planificado | Realidad Piloto | Brecha |
|---------|-------------|-----------------|--------|
| Exito ingesta Tier 1 | >= 95% | 63.6% promedio (8 ctos) | -31.4 pts |
| Clasificacion dominio | Rule-based determinista | Funcional pero no validada en 320 ctos | Escala |
| Normalizacion Tier 2 | normalize_tier2.py | No implementado aun | Bloqueante para 14/26 dirs |
| Validacion post-ingesta | validate_ingesta.py | Solo manual via v3 scripts | Sin automatizar |
| Archivos imagen (TIF/JPG) | No contemplados | 50%+ de fallas son imagenes | **Brecha critica** |
| Cronograma 4 semanas | Lineal secuencial | Piloto tomo ~28h solo ingesta | Subestimado para 320 ctos |

**Diagnostico principal:** El plan asume que los archivos `*.content.md` contienen toda la
informacion relevante del contrato. **Esto es falso.** Los informes tecnicos contienen
figuras, mapas, secciones sismicas, columnas estratigraficas y perfiles geofisicos cuya
interpretacion textual en el `.content.md` es incompleta o ausente. Esto explica los scores
bajos en preguntas basadas en imagenes (35-48% en CT 060).

### 0.2 Diagnostico del PLAN_Ingesta_Multiagentes_Especializados.md

El plan multi-agente (2026-02-16) es ambicioso y bien estructurado con 10 agentes (8 dominio
+ 1 cross-domain + 1 validador), 8 dominios geocientificos, ontologias NER especializadas y
colecciones globales con metadata. Sus principales meritos:

- Colecciones globales + metadata de contrato (escalable)
- Chunking variable por dominio (sismica 700 tokens, cartografia 600, etc.)
- Ontologia NER por dominio (16 etiquetas sismica, 22 offshore, etc.)
- Banco de preguntas calibradas por agente (72 preguntas totales)

Pero sus limitaciones criticas son:

1. **No contempla interpretacion de imagenes** — El pipeline NV-Ingest extrae texto via OCR
   (PaddleOCR) pero NO interpreta el contenido semantico de figuras geologicas/geofisicas.
2. **Escala limitada a 26 directorios** — El universo real es de **399 contratos** en
   `/mnt/RepositorioGG/Contratos VT/` con **320 directorios ORGANIZADO** en F-DATA-PDF.
3. **Evaluacion solo automatica** — El delta auto vs experto de 4-17 pts demuestra que el
   scoring automatico es insuficiente como unico metodo.
4. **Sin estrategia de re-ingesta selectiva** — Si un contrato falla, no hay mecanismo para
   reingestar solo los documentos problematicos.

### 0.3 Leccion Clave del Piloto: Las Imagenes Son el Cuello de Botella

La evaluacion experta de 80 preguntas (4 contratos x 20 preguntas) revelo que:

```
IMPACTO DE IMAGENES EN CALIDAD RAG
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Preguntas SIN imagenes:     Score experto promedio = 85.2%
Preguntas CON imagenes:     Score experto promedio = 52.3%
                            Delta = -32.9 puntos

Peores scores (todos relacionados con imagenes):
  CT 060 Q13 (seccion sismica):    35%
  CT 060 Q18 (mapa de coberturas): 40%
  CT 060 Q11 (mapa geologico):     45%
  CT 535 Q11 (mapa anomalias):     48%

Conclusion: El pipeline actual es CIEGO a las imagenes.
Las figuras de informes geologicos/geofisicos contienen
hasta el 40% de la informacion tecnica critica de un contrato.
```

---

## 1. PROPUESTA: ESTRATEGIA DE INGESTA AVANZADA

### 1.1 Vision General

Esta propuesta unifica y supera ambos planes anteriores con una **estrategia de 3 capas**:

```
ARQUITECTURA DE INGESTA AVANZADA — 3 CAPAS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

╔═══════════════════════════════════════════════════════════════╗
║  CAPA 1: INGESTA BASE (Local — NV-Ingest Pipeline)           ║
║  ┌─────────────────────────────────────────────────────────┐ ║
║  │ • 320 directorios ORGANIZADO de F-DATA-PDF              │ ║
║  │ • Extraccion texto via NV-Ingest + PaddleOCR            │ ║
║  │ • *.content.md → docs_content (Milvus)                  │ ║
║  │ • Metadata: contract_id, domain, source_path            │ ║
║  │ • Chunking variable por dominio (512-700 tokens)        │ ║
║  │ • Ejecuta en serverbien (4x H100 NVL)                  │ ║
║  └─────────────────────────────────────────────────────────┘ ║
║                         │                                     ║
║                         ▼                                     ║
╠═══════════════════════════════════════════════════════════════╣
║  CAPA 2: ENRIQUECIMIENTO DE IMAGENES (Cloud — Opus/GPT)      ║
║  ┌─────────────────────────────────────────────────────────┐ ║
║  │ • Detectar PDFs con figuras criticas (INF/*.pdf)        │ ║
║  │ • Extraer paginas con imagenes (PyMuPDF/pdf2image)      │ ║
║  │ • Enviar a Claude Opus 4.6 o GPT-5.2 (vision)          │ ║
║  │ • Generar interpretacion geologica/geofisica textual    │ ║
║  │ • Crear *.vision_analysis.md por cada figura            │ ║
║  │ • Ingestar interpretaciones al RAG local (Milvus)       │ ║
║  │ • Metadata: image_source, page, contract_id, domain     │ ║
║  └─────────────────────────────────────────────────────────┘ ║
║                         │                                     ║
║                         ▼                                     ║
╠═══════════════════════════════════════════════════════════════╣
║  CAPA 3: EVALUACION AVANZADA (Cloud — Opus/GPT como juez)    ║
║  ┌─────────────────────────────────────────────────────────┐ ║
║  │ • Banco de preguntas por dominio (72+ preguntas)        │ ║
║  │ • Consulta al LLM NIM local (RAG + generate)            │ ║
║  │ • Evaluacion experta via Opus 4.6 / GPT-5.2             │ ║
║  │ • Scoring 5 dimensiones + validacion de citas           │ ║
║  │ • Metricas comparativas: NIM-solo vs NIM+vision         │ ║
║  │ • Decision: ok / reingestar / manual_review             │ ║
║  └─────────────────────────────────────────────────────────┘ ║
╚═══════════════════════════════════════════════════════════════╝
```

### 1.2 Alcance: Universo Completo de Contratos

```
INVENTARIO — FUENTES DE DATOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Repositorio origen:  /mnt/RepositorioGG/Contratos VT/
                     399 elementos totales

Datos procesados:    /mnt/FDATA/F-DATA-PDF/
                     410 elementos totales
                     320 directorios ORGANIZADO (con datos preprocesados)

Relacion:
  • Contratos VT contiene los PDF originales de los contratos ANH
  • F-DATA-PDF contiene la version organizada con *.content.md y *.metadata.json
  • 320 de 399 ya tienen directorio ORGANIZADO en F-DATA-PDF
  • 79 contratos restantes requieren organizacion previa (Tier 3)

Piloto previo (8 contratos):
  • 22,660 archivos procesados
  • 14,417 ingestados exitosamente (63.6%)
  • 4 contratos evaluados con 80 preguntas → 79.56% score experto

Estado actual Milvus: 14 colecciones, ~141,094 entidades
```

---

## 2. CAPA 1: INGESTA BASE MASIVA

### 2.1 Clasificacion de los 320 Directorios

Se mantiene la estrategia de clasificacion por dominio del plan multi-agente, escalada a 320:

| Dominio | Contratos Estimados | % del Total | Keywords Clasificacion |
|---------|:------------------:|:-----------:|----------------------|
| Sismica (2D/3D) | ~102 (32%) | 32% | sismic, seismic, 2D, 3D, BGP, GEOTEC |
| Geofisica Aerea | ~26 (8%) | 8% | aerograv, aeromagn, CARSON, CGG, SANDER |
| Geofisica Terrestre | ~16 (5%) | 5% | gravimetr, magnetotelur, resistivid, EM |
| Offshore/Batimetria | ~26 (8%) | 8% | batimetr, multihaz, offshore, DIMAR, INVEMAR |
| Perforacion/Pozos | ~32 (10%) | 10% | pozo, perforac, well, SCHLUMBERGER, drilling |
| Cartografia Geologica | ~61 (19%) | 19% | cartograf, geologic, mapeo, ANTEK, GEMS |
| Geoquimica | ~16 (5%) | 5% | geoquim, TOC, Ro, pirolisis, Rock-Eval |
| Generico | ~41 (13%) | 13% | Fallback: convenios, admin, multi-disciplinario |
| **TOTAL** | **~320** | **100%** | |

### 2.2 Niveles de Madurez (3 Tiers)

```
CLASIFICACION POR MADUREZ — 320 DIRECTORIOS + 79 PENDIENTES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TIER 1 — Listos para ingesta directa
  Criterio: Tienen *.content.md + *.metadata.json como pares 1:1
  Cantidad estimada: ~80 directorios (25%)
  Archivos estimados: ~120,000 pares content/metadata
  Accion: Ingesta directa via ingest_from_manifest.py

TIER 2 — Requieren normalizacion
  Criterio: Tienen *.md y/o *.json con formato alternativo
  Cantidad estimada: ~240 directorios (75%)
  Archivos estimados: ~60,000 documentos mixtos
  Accion: normalize_tier2.py → staging → ingesta

TIER 3 — Requieren organizacion completa
  Criterio: Solo existen en Contratos VT, sin directorio ORGANIZADO
  Cantidad estimada: ~79 contratos
  Accion: Organizacion manual o semi-automatica → Tier 2 → ingesta
  Prioridad: BAJA (post-batch de 320)
```

### 2.3 Estrategia de Ingesta por Oleadas

En lugar del enfoque secuencial de los planes anteriores, se propone **ingesta por oleadas**
ordenadas por prioridad y volumen:

```
OLEADAS DE INGESTA — ORDEN DE EJECUCION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

OLEADA 1: Tier 1 de alto impacto (40 contratos, ~80,000 docs)
  Criterio: Contratos con >100 archivos content.md
  Dominios: Sismica (BGP, GEOKINETICS), Geof. Aerea (CARSON x6),
            Cartografia (UPTC, UCALDAS, LITHOSPERA)
  Tiempo estimado: ~24 horas
  Filtro de archivos: SOLO *.content.md y GIS/*.md
    (excluir TIF, JPG, PNG, LAS binarios — no aportan al RAG textual)

OLEADA 2: Tier 1 restante (40 contratos, ~40,000 docs)
  Criterio: Contratos Tier 1 con <100 archivos
  Tiempo estimado: ~12 horas

OLEADA 3: Tier 2 dominios prioritarios (80 contratos)
  Criterio: Sismica + Geof. Aerea + Cartografia Tier 2
  Accion: normalize_tier2.py → staging → ingesta
  Tiempo estimado: ~36 horas (incluye normalizacion)

OLEADA 4: Tier 2 restante (160 contratos)
  Criterio: Demas dominios Tier 2
  Tiempo estimado: ~48 horas

OLEADA 5: Tier 3 (79 contratos)
  Criterio: Organizacion + ingesta
  Tiempo estimado: Variable (requiere revision manual)
```

### 2.4 Filtrado Inteligente de Archivos

La leccion del piloto es clara: **no todos los archivos aportan al RAG.**

```
REGLAS DE FILTRADO PRE-INGESTA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

INCLUIR (alto valor RAG):
  *.content.md          — Texto extraido de informes (nucleo del RAG)
  *.metadata.json       — Metadata estructurada (filtros de consulta)
  GIS/*.md              — Descripcion de shapefiles (datos espaciales)
  *_metadata.md (LAS)   — Metadatos de registros de pozo

EXCLUIR (bajo/nulo valor RAG):
  *.tif, *.tiff         — Imagenes raster (→ enviar a Capa 2)
  *.jpg, *.jpeg, *.png  — Imagenes (→ enviar a Capa 2)
  *.las, *.LAS          — Binarios de registros de pozo
  *.shp, *.shx, *.dbf   — Binarios GIS (ya cubiertos por GIS/*.md)
  *.zip, *.rar          — Comprimidos
  *.exe, *.dll          — Ejecutables

IMPACTO ESTIMADO:
  Total archivos sin filtro:    ~180,000
  Total archivos con filtro:    ~120,000  (reduccion del 33%)
  Archivos imagen excluidos:    ~45,000   (candidatos para Capa 2)
  Tiempo de ingesta ahorrado:   ~40%
  Calidad RAG textual:          Sin degradacion (imagenes no aportaban texto util)
```

### 2.5 Colecciones Vectoriales

Se mantiene la estrategia de **4 colecciones globales** del plan multi-agente, con
mejoras de metadata:

```
COLECCIONES MILVUS — DISEÑO FINAL
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. docs_content (PRINCIPAL)
   Fuente: *.content.md + *.vision_analysis.md (Capa 2)
   Embedding: 2048 dim (NV-EmbedQA-1B-v2)
   Metadata: contract_id, domain, source_type [text|vision], source_path
   Estimacion: ~600,000 chunks (120K docs * 5 chunks/doc promedio)

2. docs_metadata
   Fuente: *.metadata.json
   Para: Clasificacion, filtrado estructurado, enriquecimiento

3. gis_metadata
   Fuente: GIS/*.md
   Para: Consultas espaciales, capas GIS

4. well_logs
   Fuente: *_metadata.md (LAS)
   Para: Registros de pozo, curvas, intervalos
```

---

## 3. CAPA 2: ENRIQUECIMIENTO DE IMAGENES CON IA CLOUD

### 3.1 El Problema

Los informes tecnicos de contratos de la ANH contienen figuras criticas que representan
hasta el 40% de la informacion tecnica:

| Tipo de Imagen | Dominio | Informacion Contenida | Ejemplo |
|----------------|---------|----------------------|---------|
| Secciones sismicas | Sismica | Horizontes, fallas, reflectores | Linea sismica 2D interpretada |
| Mapas de anomalias | Geof. Aerea | Anomalias Bouguer, magneticas, basamento | Mapa gravimetrico regional |
| Columnas estratigraficas | Cartografia | Formaciones, espesores, edades, litologias | Columna del Cretacico |
| Perfiles de pozo | Perforacion | Registros electricos, topes formacionales | Log compuesto pozo X-1 |
| Mapas geologicos | Cartografia | Unidades, estructuras, contactos | Plancha geologica 1:25,000 |
| Diagramas Rock-Eval | Geoquimica | TOC vs HI, tipo kerogeno, madurez | Van Krevelen diagram |
| Modelos 2D/3D | Geof. Terrestre | Resistividad, inversiones, cortes | Perfil gravimetrico modelado |
| Batimetria | Offshore | Geoformas, profundidades, backscatter | DTM multihaz coloreado |

**Estas figuras no pueden ser interpretadas por PaddleOCR ni por el LLM Nemotron-49B local.**
Se requiere un modelo con capacidad de vision avanzada.

### 3.2 Solucion: Pipeline de Interpretacion de Imagenes

```
PIPELINE DE INTERPRETACION DE IMAGENES — CAPA 2
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PASO 1: Identificar PDFs con figuras criticas
─────────────────────────────────────────────
  Criterio: Archivos en subdirectorios INF/ de cada contrato
  Patron: *informe*, *interpretacion*, *resultados*, *final*
  Estimacion: ~15,000-25,000 PDFs de informes en 320 contratos
  Herramienta: Script Python con reglas de nombre + heuristica de paginas

PASO 2: Extraer paginas con imagenes
─────────────────────────────────────
  Herramienta: PyMuPDF (fitz) + pdf2image
  Criterio de deteccion:
    - Paginas con >30% de area cubierta por imagenes
    - Paginas con figuras detectadas por PyMuPDF (xref de imagenes)
    - Paginas que coinciden con patrones "Figura N", "Fig. N", "Mapa N"
  Output: /home/user/ingesta/vision_staging/{contract_id}/page_NNN.png
  Estimacion: ~80,000-150,000 paginas con figuras en 320 contratos

PASO 3: Clasificar por prioridad de interpretacion
───────────────────────────────────────────────────
  PRIORIDAD ALTA (interpretar con Opus 4.6):
    - Secciones sismicas interpretadas
    - Mapas de anomalias geofisicas con interpretacion
    - Columnas estratigraficas con formaciones nombradas
    - Modelos geologicos 2D/3D
    - Mapas geologicos con leyenda

  PRIORIDAD MEDIA (interpretar con GPT-5.2, mas economico):
    - Graficas de datos (histogramas, crossplots)
    - Tablas complejas renderizadas como imagen
    - Mapas de ubicacion simples
    - Fotografias de afloramientos

  PRIORIDAD BAJA (omitir):
    - Logos, portadas, firmas
    - Paginas de texto plano mal escaneadas (ya cubierto por OCR)
    - Imagenes decorativas sin contenido tecnico

PASO 4: Generar interpretacion textual via IA Cloud
────────────────────────────────────────────────────
  Modelo primario:   Claude Opus 4.6 (vision + razonamiento profundo)
  Modelo secundario: GPT-5.2 (vision + costo optimizado para volumen)

  Prompt de interpretacion (adaptado por dominio):

  ┌──────────────────────────────────────────────────────────────┐
  │ SYSTEM: Eres un {ROL_DOMINIO} experto de la ANH Colombia.   │
  │ Analiza esta figura de un informe tecnico del contrato      │
  │ {contract_id} ({domain}).                                    │
  │                                                              │
  │ INSTRUCCIONES:                                               │
  │ 1. Describe el TIPO de figura (mapa, seccion, columna, etc) │
  │ 2. Identifica TODOS los elementos tecnicos visibles:        │
  │    - Formaciones, unidades, estructuras, fallas              │
  │    - Valores numericos (profundidades, espesores, anomalias) │
  │    - Coordenadas, escalas, orientaciones                     │
  │    - Leyendas, simbologias, convenciones                     │
  │ 3. Interpreta el SIGNIFICADO geologico/geofisico             │
  │ 4. Identifica RELACIONES con otras figuras o datos del       │
  │    contrato                                                  │
  │ 5. Usa terminologia tecnica en espanol (ANH Colombia)        │
  │                                                              │
  │ OUTPUT: Markdown estructurado con secciones claras.          │
  │ NO inventes datos que no esten visibles en la imagen.        │
  └──────────────────────────────────────────────────────────────┘

  Output: {contract_id}_page_NNN_vision_analysis.md

PASO 5: Ingestar interpretaciones al RAG local
───────────────────────────────────────────────
  Las interpretaciones se ingestan como documentos adicionales en
  la coleccion docs_content con metadata especial:

  custom_metadata:
    contract_id: "035_2008"
    domain: "onshore_geophysics"
    source_type: "vision_analysis"
    source_pdf: "INF/0352335/informe_final.pdf"
    source_page: 47
    vision_model: "claude-opus-4-6"
    analysis_date: "2026-02-18"

  Esto permite:
    - Filtrar por source_type="vision_analysis" para medir impacto
    - Trazar cada interpretacion a su PDF y pagina original
    - Comparar calidad RAG con y sin interpretaciones de imagenes
```

### 3.3 Seleccion de Modelo por Tipo de Imagen

```
MATRIZ DE ASIGNACION MODELO ↔ TIPO DE IMAGEN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

┌───────────────────────┬──────────────┬──────────────┬──────────────┐
│ Tipo de Imagen        │ Claude Opus  │ GPT-5.2      │ Omitir       │
│                       │ 4.6          │              │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Seccion sismica       │ ★★★          │              │              │
│ interp.               │ Razonamiento │              │              │
│                       │ profundo     │              │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Mapa anomalias geofis │ ★★★          │              │              │
│                       │ Precision    │              │              │
│                       │ numerica     │              │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Columna estrat.       │ ★★★          │              │              │
│                       │ Formaciones  │              │              │
│                       │ y edades     │              │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Modelo geologico 2D/3D│ ★★★          │              │              │
│                       │ Interpret.   │              │              │
│                       │ compleja     │              │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Mapa geologico        │              │ ★★★          │              │
│                       │              │ Alto volumen │              │
│                       │              │ costo optimo │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Graficas datos        │              │ ★★★          │              │
│                       │              │ Extraccion   │              │
│                       │              │ valores      │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Tablas como imagen    │              │ ★★★          │              │
│                       │              │ OCR mejorado │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Foto afloramiento     │              │ ★★           │              │
│                       │              │ Descripcion  │              │
│                       │              │ litologica   │              │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Mapa ubicacion simple │              │              │ ★            │
│                       │              │              │ Bajo valor   │
├───────────────────────┼──────────────┼──────────────┼──────────────┤
│ Logos, portadas       │              │              │ ★            │
│                       │              │              │ Nulo valor   │
└───────────────────────┴──────────────┴──────────────┴──────────────┘

Estimacion de volumen por modelo:
  Claude Opus 4.6:  ~30,000 imagenes (prioridad alta, 20% del total)
  GPT-5.2:          ~70,000 imagenes (prioridad media, 47% del total)
  Omitir:           ~50,000 imagenes (baja prioridad, 33% del total)
```

### 3.4 Optimizacion de Costos Cloud

```
ESTIMACION DE COSTOS — INTERPRETACION DE IMAGENES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Supuestos:
  - Promedio 1 imagen = 1 pagina = ~1000 tokens de imagen + ~500 tokens prompt
  - Respuesta promedio: ~800 tokens de analisis
  - Batch API disponible para ambos proveedores (50% descuento)

Claude Opus 4.6 (via Batch API):
  30,000 imagenes × ($0.0075/imagen input + $0.0188/imagen output)
  = 30,000 × ~$0.026 = ~$780 USD

GPT-5.2 (via Batch API):
  70,000 imagenes × ($0.005/imagen input + $0.010/imagen output)
  = 70,000 × ~$0.015 = ~$1,050 USD

TOTAL ESTIMADO: ~$1,830 USD
  (para 100,000 figuras de 320 contratos)

Estrategias de reduccion:
  1. Batch API (ambos): -50% costo → ~$915 USD
  2. Deduplicacion: figuras repetidas entre contratos → -15%
  3. Filtrado agresivo de figuras sin valor tecnico → -20%
  Costo optimizado: ~$600-700 USD para 320 contratos
```

---

## 3A. IMPLEMENTACION TECNICA: VISION → RAG LLM NIM NVIDIA

Esta seccion detalla **paso a paso** como integrar las interpretaciones de imagenes
generadas por Opus 4.6 / GPT-5.2 dentro de la arquitectura existente del NVIDIA RAG
Blueprint v2.3.0 desplegado en `serverbien`.

### 3A.1 Arquitectura de Referencia del Stack NVIDIA RAG

```
STACK NVIDIA RAG BLUEPRINT v2.3.0 — SERVICIOS ACTIVOS (16 contenedores)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

╔══════════════════════════════════════════════════════════════════════╗
║ CAPA DE CONSULTA (puerto 8081)                                      ║
║ ┌──────────────┐ ┌─────────────────────┐ ┌────────────────────────┐║
║ │ rag-server   │ │ nim-llm-ms          │ │ nemoretriever-ranking  │║
║ │ (Blueprint   │ │ (Nemotron-Super-49B)│ │ (NV-RerankQA-1B-v2)   │║
║ │  RAG 2.3.0)  │ │ GPU 0-1 (93% VRAM) │ │ GPU 2                  │║
║ └──────┬───────┘ └─────────────────────┘ └────────────────────────┘║
║        │ search → retrieve → rerank → generate                      ║
╠══════════════════════════════════════════════════════════════════════╣
║ CAPA DE EMBEDDING                                                    ║
║ ┌──────────────────────────┐                                        ║
║ │ nemoretriever-embedding  │ Modelo: llama-3.2-nv-embedqa-1b-v2    ║
║ │ Dimension: 2048          │ GPU 3                                   ║
║ └──────────────────────────┘                                        ║
╠══════════════════════════════════════════════════════════════════════╣
║ CAPA DE ALMACENAMIENTO                                               ║
║ ┌─────────────────┐  ┌─────────────┐  ┌────────────────┐           ║
║ │ milvus-standalone│  │ milvus-minio│  │ milvus-etcd    │           ║
║ │ (v2.6.2-gpu)    │  │ Object Store│  │ Metadata Store │           ║
║ │ Puerto 19530    │  │             │  │                │           ║
║ └─────────────────┘  └─────────────┘  └────────────────┘           ║
╠══════════════════════════════════════════════════════════════════════╣
║ CAPA DE INGESTA (puerto 8082)                                        ║
║ ┌──────────────────┐  ┌──────────────────────────────────────┐     ║
║ │ ingestor-server  │  │ nv-ingest-ms-runtime (NV-Ingest)     │     ║
║ │ (Blueprint 2.3.0)│  │ ┌──────────┐ ┌──────────────────────┐│     ║
║ │ POST /v1/documents│  │ │PaddleOCR │ │page-elements-v2      ││     ║
║ │ GET  /v1/status  │  │ │(x2 inst) │ │graphic-elements-v1   ││     ║
║ │ POST /v1/collection│ │ └──────────┘ │table-structure-v1    ││     ║
║ └──────────────────┘  │               └──────────────────────┘│     ║
║                        └──────────────────────────────────────┘     ║
║ ┌──────────────┐                                                    ║
║ │ redis-stack  │  Cola de tareas, cache de ingesta                  ║
║ └──────────────┘                                                    ║
╚══════════════════════════════════════════════════════════════════════╝
```

**Punto critico:** El pipeline NV-Ingest usa PaddleOCR + page-elements + graphic-elements
para procesar PDFs, pero estos NIMs **solo extraen texto** (OCR) y **detectan layout**
(tablas, graficos). **No interpretan el contenido semantico de las figuras.**

Cuando una seccion sismica entra al pipeline, PaddleOCR extrae etiquetas como
"CDP 1200", "TWT 2.0s", "Fm. Guadalupe" — fragmentos aislados sin contexto.
Lo que necesitamos es: *"Seccion sismica que muestra un anticlinal fallado en el
intervalo 1.5-2.5s TWT, con la Formacion Guadalupe como reflector principal y
una falla inversa con rumbo N30E que desplaza el reflector ~200ms."*

### 3A.2 Donde se Insertan las Interpretaciones de Vision

El punto de insercion es **despues del pipeline NV-Ingest y antes de las consultas RAG**:

```
FLUJO DE DATOS MODIFICADO — CON CAPA DE VISION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FLUJO ORIGINAL (sin vision):
  PDF → ingestor-server → NV-Ingest (OCR+layout) → embedding → Milvus
  Consulta → rag-server → Milvus search → reranker → Nemotron-49B → respuesta

FLUJO MODIFICADO (con vision):
  PDF ───┬──→ ingestor-server → NV-Ingest → embedding → Milvus (texto)
         │
         └──→ extract_pdf_images.py (LOCAL)
                   │
                   ▼
              interpret_images_cloud.py (CLOUD: Opus 4.6 / GPT-5.2)
                   │
                   ▼
              *.vision_analysis.md (archivo local en staging)
                   │
                   ▼
              ingestor-server → NV-Ingest → embedding → Milvus (vision)
                                    ↑
                    MISMO endpoint POST /v1/documents
                    MISMA coleccion docs_content
                    METADATA adicional: source_type="vision_analysis"

  Consulta → rag-server → Milvus search (texto + vision) → reranker → respuesta
```

**El insight fundamental:** Las interpretaciones de vision se ingestan como **documentos
de texto normales** via el mismo `POST /v1/documents` del ingestor-server. El stack
NVIDIA no necesita ninguna modificacion. Lo que cambia es el **contenido** del documento:
en vez de texto OCR fragmentado, contiene una interpretacion geologica completa.

### 3A.3 Formato del Archivo vision_analysis.md

Cada interpretacion se genera como un archivo `.md` compatible con el pipeline existente:

```markdown
---
doc_type: docs_content
collection: docs_content
contract: "ORGANIZADO_035_2008_CT_ANH_CARSON"
contract_id: "035_2008"
domain: "onshore_geophysics"
source_type: "vision_analysis"
source_pdf: "INF/0352335/Informe_Final_Interpretacion.pdf"
source_page: 47
figure_id: "Figura_12"
figure_type: "mapa_anomalias_bouguer"
vision_model: "claude-opus-4-6"
analysis_date: "2026-02-20"
---

# Interpretacion de Figura — Mapa de Anomalia de Bouguer Residual

## Tipo de Figura
Mapa de anomalia de Bouguer residual del area del contrato 035/2008
(Cordillera Oriental, sector Soapaga - piedemonte Llanos Orientales).

## Elementos Tecnicos Identificados

### Anomalias Principales
- **Anomalia negativa central** (-25 a -35 mGal): Alineada en direccion
  NNE-SSW, coincide con el eje del Sinclinal de Tunja. Indica un deficit
  de masa asociado a sedimentos de baja densidad (Fm. Guaduas, Fm. Bogota).
- **Anomalia positiva oriental** (+5 a +15 mGal): Corresponde al bloque
  levantado de la Falla de Soapaga. Refleja basamento cristalino somero.
- **Gradiente fuerte NW** (>5 mGal/km): Marca el frente de cabalgamiento
  de la Cordillera Oriental sobre el piedemonte llanero.

### Estructuras Geologicas
- Falla de Soapaga: Expresion clara como gradiente lineal N30E
- Falla de Boyaca: Gradiente moderado, desplaza anomalia ~8 km
- Sinclinal de Tunja: Minimo gravimetrico elongado NNE

### Valores Numericos
- Rango de anomalia: -35 mGal a +15 mGal
- Contraste de densidad estimado: 0.20-0.25 g/cm3
- Extension del mapa: ~120 x 80 km
- Separacion de lineas de vuelo: 2 km

### Coordenadas y Escala
- Esquina NW: 5°45'N, 73°45'W
- Esquina SE: 5°05'N, 73°05'W
- Escala original: 1:250,000
- Proyeccion: Magna-Sirgas / Colombia Bogota zone

## Interpretacion Geologica
El patron de anomalias es consistente con un sistema de fallas inversas
de vergencia oriental (cinturon plegado de la Cordillera Oriental) que
cabalga sedimentos cretacicos sobre los depositos terciarios del piedemonte.
La anomalia negativa central refleja el sinclinal con relleno sedimentario
de baja densidad (2.35-2.45 g/cm3), mientras que el alto oriental
indica basamento pre-Cretacico a profundidades estimadas de 3-5 km.

## Relacion con Otros Datos del Contrato
- Complementa la interpretacion aeromagnetica (Figura 15)
  que muestra alineamientos magneticos coincidentes con las fallas
- Los pozos exploratorios GUAHIBOS-1 y PUINAVES-1 se ubican sobre
  el gradiente oriental, zona de interes exploratorio
- La deconvolucion de Euler (Figura 18) indica soluciones de basamento
  a profundidades de 4-6 km en la zona del sinclinal
```

### 3A.4 Pipeline Tecnico: Del PDF Original al Chunk en Milvus

#### Paso 1: Extraer Paginas con Figuras (Local — serverbien)

```python
#!/usr/bin/env python3
"""extract_pdf_images.py — Extrae paginas con figuras de PDFs de informes"""

import fitz  # PyMuPDF
import os, json, csv
from pathlib import Path

def has_significant_images(page, min_image_area_ratio=0.15):
    """Detecta si una pagina tiene imagenes que cubren >15% del area."""
    page_area = page.rect.width * page.rect.height
    image_area = 0
    for img in page.get_images(full=True):
        xref = img[0]
        try:
            bbox = page.get_image_bbox(img)
            if bbox:
                image_area += bbox.width * bbox.height
        except:
            pass
    return (image_area / page_area) > min_image_area_ratio if page_area > 0 else False

def has_figure_label(page):
    """Detecta si el texto de la pagina contiene etiquetas de figuras."""
    text = page.get_text("text").lower()
    labels = ["figura", "fig.", "figure", "mapa", "seccion sismica",
              "columna estrat", "perfil", "modelo 2d", "modelo 3d",
              "diagrama", "corte geolog", "seccion geolog"]
    return any(label in text for label in labels)

def extract_figure_pages(pdf_path, output_dir, contract_id, domain):
    """Extrae paginas con figuras como PNG + genera manifest."""
    doc = fitz.open(pdf_path)
    figures = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        if has_significant_images(page) or has_figure_label(page):
            # Renderizar pagina como PNG (300 DPI para vision models)
            mat = fitz.Matrix(300/72, 300/72)
            pix = page.get_pixmap(matrix=mat)
            png_filename = f"{contract_id}_p{page_num+1:04d}.png"
            png_path = Path(output_dir) / png_filename
            pix.save(str(png_path))

            # Extraer texto contextual de la pagina (caption, labels)
            page_text = page.get_text("text")[:500]

            figures.append({
                "contract_id": contract_id,
                "domain": domain,
                "source_pdf": str(pdf_path),
                "page_number": page_num + 1,
                "total_pages": len(doc),
                "png_path": str(png_path),
                "page_text_snippet": page_text,
                "has_images": has_significant_images(page),
                "has_figure_label": has_figure_label(page),
            })

    doc.close()
    return figures
```

**Rendimiento estimado:** ~2 seg/PDF, ~50,000 PDFs → ~28 horas en serverbien.
Se puede paralelizar con `multiprocessing.Pool(workers=8)` → ~4 horas.

#### Paso 2: Clasificar Figuras por Prioridad (Local)

```python
"""classify_images.py — Clasifica figuras por prioridad y asigna modelo cloud."""

# Reglas de clasificacion basadas en texto contextual + dominio
PRIORITY_RULES = {
    "alta": {  # → Claude Opus 4.6
        "patterns": [
            "seccion sismica", "seccion geolog", "modelo 2d", "modelo 3d",
            "anomalia bouguer", "anomalia magnetica", "mapa gravimetr",
            "columna estrat", "perfil compuesto", "interpretacion",
            "inversion 2d", "deconvolucion euler", "mapa estructural",
        ],
        "domains_boost": ["seismic_acquisition", "onshore_geophysics",
                          "terrestrial_geophysics"],
    },
    "media": {  # → GPT-5.2
        "patterns": [
            "mapa geolog", "mapa ubicacion", "tabla", "histograma",
            "crossplot", "diagrama", "fotografia", "afloramiento",
            "grafica", "curva", "rock-eval", "van krevelen",
        ],
        "domains_boost": ["geological_mapping", "geochemistry",
                          "well_drilling"],
    },
    "baja": {  # → Omitir
        "patterns": [
            "logo", "portada", "indice", "contenido", "firma",
            "certificado", "acta", "pagina legal",
        ],
    },
}

def classify_figure(figure_info):
    """Retorna: ('alta'|'media'|'baja', 'opus-4-6'|'gpt-5-2'|None)"""
    text = figure_info["page_text_snippet"].lower()
    domain = figure_info["domain"]

    for priority, rules in PRIORITY_RULES.items():
        for pattern in rules["patterns"]:
            if pattern in text:
                if priority == "alta":
                    return "alta", "claude-opus-4-6"
                elif priority == "media":
                    return "media", "gpt-5-2"
                else:
                    return "baja", None

    # Fallback por dominio
    if domain in ["seismic_acquisition", "onshore_geophysics"]:
        return "media", "gpt-5-2"  # Dominios tecnicos → al menos GPT
    return "baja", None
```

#### Paso 3: Interpretar con Modelos Cloud (Opus 4.6 / GPT-5.2)

```python
"""interpret_images_cloud.py — Envia figuras a modelos cloud y genera .vision_analysis.md"""

import anthropic
import openai
import base64, json, time
from pathlib import Path

# ─── PROMPTS POR DOMINIO ───

VISION_PROMPTS = {
    "seismic_acquisition": """Eres un geofisico sismologo experto de la ANH Colombia.
Analiza esta figura extraida del informe tecnico del contrato {contract_id}.

INSTRUCCIONES OBLIGATORIAS:
1. Identifica el TIPO de figura (seccion sismica, mapa de cobertura, diagrama de
   adquisicion, seccion tiempo, seccion profundidad, etc.)
2. Describe TODOS los elementos tecnicos visibles:
   - Horizontes sismicos (nombres, TWT/profundidad, caracter del reflector)
   - Fallas (tipo, rumbo, desplazamiento estimado)
   - Velocidades de intervalo si se muestran
   - Parametros de adquisicion (fold, bin size, offset) si aparecen
   - CDP, estacas, lineas identificadas
3. Interpreta la estructura geologica que muestra la figura
4. Incluye TODOS los valores numericos visibles (coordenadas, profundidades,
   velocidades, angulos, distancias)
5. Escribe en espanol tecnico. No inventes datos que no esten en la imagen.""",

    "onshore_geophysics": """Eres un geofisico de metodos potenciales experto de la
ANH Colombia. Analiza esta figura del contrato {contract_id}.

INSTRUCCIONES OBLIGATORIAS:
1. Identifica el TIPO (mapa de anomalia Bouguer, mapa magnetico, perfil
   gravimetrico, modelo 2D, deconvolucion de Euler, mapa de primera derivada, etc.)
2. Describe los elementos geofisicos:
   - Anomalias (signo, magnitud en mGal o nT, extension, orientacion)
   - Gradientes y sus direcciones
   - Soluciones de Euler si se muestran (profundidades, indice estructural)
   - Contornos, isolineas, valores de referencia
3. Correlaciona con estructuras geologicas conocidas
4. Extrae TODOS los valores numericos visibles
5. Espanol tecnico. No inventes datos.""",

    "geological_mapping": """Eres un geologo cartografo experto de la ANH Colombia.
Analiza esta figura del contrato {contract_id}.

INSTRUCCIONES OBLIGATORIAS:
1. Identifica el TIPO (mapa geologico, columna estratigrafica, corte geologico,
   seccion estructural, mapa de formaciones, etc.)
2. Describe:
   - Unidades geologicas (nombres, edades, litologias, colores del mapa)
   - Contactos (concordantes, discordantes, fallados)
   - Estructuras (pliegues, fallas, tipo, orientacion)
   - Espesores de formaciones si se muestran
   - Escala, proyeccion, planchas
3. Interpreta la evolucion geologica visible
4. Extrae TODOS los valores numericos
5. Espanol tecnico. No inventes datos.""",

    # ... (prompts para los 5 dominios restantes con la misma estructura)
    "generic": """Eres un geocientfico del BIEN de la ANH Colombia.
Analiza esta figura del contrato {contract_id}.
Describe el tipo de figura, todos los elementos tecnicos visibles,
valores numericos, y su interpretacion geologica/geofisica.
Espanol tecnico. No inventes datos que no esten en la imagen.""",
}

# ─── FUNCIONES DE LLAMADA A MODELOS ───

def interpret_with_opus(png_path: str, contract_id: str, domain: str,
                         page_text: str) -> str:
    """Llama a Claude Opus 4.6 via Anthropic API con vision."""
    client = anthropic.Anthropic()  # Lee ANTHROPIC_API_KEY de .env

    with open(png_path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    prompt = VISION_PROMPTS.get(domain, VISION_PROMPTS["generic"])
    prompt = prompt.format(contract_id=contract_id)

    # Agregar contexto de texto de la pagina si existe
    user_content = []
    if page_text.strip():
        user_content.append({
            "type": "text",
            "text": f"Contexto textual de la pagina del PDF:\n{page_text[:300]}"
        })
    user_content.append({
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": "image/png",
            "data": image_data,
        }
    })
    user_content.append({
        "type": "text",
        "text": "Genera la interpretacion tecnica completa de esta figura."
    })

    response = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2000,
        system=prompt,
        messages=[{"role": "user", "content": user_content}],
    )
    return response.content[0].text


def interpret_with_gpt(png_path: str, contract_id: str, domain: str,
                        page_text: str) -> str:
    """Llama a GPT-5.2 via OpenAI API con vision."""
    client = openai.OpenAI()  # Lee OPENAI_API_KEY de .env

    with open(png_path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    prompt = VISION_PROMPTS.get(domain, VISION_PROMPTS["generic"])
    prompt = prompt.format(contract_id=contract_id)

    context = f"Contexto: {page_text[:300]}" if page_text.strip() else ""

    response = client.chat.completions.create(
        model="gpt-5.2",
        max_tokens=2000,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": [
                {"type": "text", "text": f"{context}\nInterpreta esta figura:"},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/png;base64,{image_data}",
                    "detail": "high"
                }}
            ]}
        ],
    )
    return response.choices[0].message.content


# ─── BATCH PROCESSING CON ANTHROPIC BATCH API ───

def create_opus_batch(figures: list) -> str:
    """Crea un batch de interpretaciones con Anthropic Batch API (50% descuento)."""
    client = anthropic.Anthropic()

    requests = []
    for fig in figures:
        with open(fig["png_path"], "rb") as f:
            image_data = base64.standard_b64encode(f.read()).decode("utf-8")

        prompt = VISION_PROMPTS.get(fig["domain"], VISION_PROMPTS["generic"])
        prompt = prompt.format(contract_id=fig["contract_id"])

        requests.append({
            "custom_id": f"{fig['contract_id']}_p{fig['page_number']:04d}",
            "params": {
                "model": "claude-opus-4-6",
                "max_tokens": 2000,
                "system": prompt,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {
                            "type": "base64",
                            "media_type": "image/png",
                            "data": image_data,
                        }},
                        {"type": "text",
                         "text": "Genera la interpretacion tecnica completa."}
                    ]
                }]
            }
        })

    # Enviar batch (procesamiento asincrono, ~50% descuento)
    batch = client.messages.batches.create(requests=requests)
    return batch.id  # Polling con client.messages.batches.retrieve(batch_id)
```

#### Paso 4: Generar el .vision_analysis.md (Local)

```python
"""generate_vision_md.py — Convierte interpretacion cloud a formato ingestable."""

from pathlib import Path
from datetime import datetime

def generate_vision_analysis_md(
    interpretation_text: str,
    contract_id: str,
    domain: str,
    contract_name: str,
    source_pdf: str,
    page_number: int,
    figure_type: str,
    vision_model: str,
    output_dir: str,
) -> Path:
    """Genera archivo .md compatible con el pipeline de staging/ingesta."""

    # Header YAML identico al formato de generate_staging.py
    header = f"""---
doc_type: docs_content
collection: docs_content
contract: "{contract_name}"
contract_id: "{contract_id}"
domain: "{domain}"
source_type: "vision_analysis"
source_pdf: "{source_pdf}"
source_page: {page_number}
figure_type: "{figure_type}"
vision_model: "{vision_model}"
analysis_date: "{datetime.now().strftime('%Y-%m-%d')}"
---"""

    # Contenido = header YAML + interpretacion del modelo cloud
    content = f"{header}\n\n{interpretation_text}\n"

    # Guardar en staging del contrato
    output_path = Path(output_dir) / f"{contract_id}_p{page_number:04d}_vision.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")

    return output_path
```

#### Paso 5: Ingestar al RAG via POST /v1/documents (Mismo Endpoint)

```python
"""ingest_vision_analyses.py — Ingesta las interpretaciones de vision al RAG NIM.

Este script usa EXACTAMENTE el mismo endpoint que ingest_from_manifest.py:
  POST http://localhost:8082/v1/documents (multipart/form-data)

La unica diferencia es el campo custom_metadata que incluye source_type='vision_analysis'.
"""

import requests, json, time, csv
from pathlib import Path

INGESTOR_URL = "http://localhost:8082/v1"

# ─── PASO 5a: Asegurar que la coleccion tenga el campo source_type ───

def ensure_collection_schema():
    """Verifica/crea la coleccion docs_content con metadata schema ampliado."""
    payload = {
        "collection_name": "docs_content",
        "embedding_dimension": 2048,
        "metadata_schema": [
            {"name": "contract_id",    "type": "string"},
            {"name": "domain",         "type": "string"},
            {"name": "contract_name",  "type": "string"},
            {"name": "source_type",    "type": "string"},   # "text" o "vision_analysis"
            {"name": "source_pdf",     "type": "string"},   # PDF origen de la figura
            {"name": "source_page",    "type": "integer"},  # Pagina del PDF
            {"name": "figure_type",    "type": "string"},   # Tipo de figura
            {"name": "vision_model",   "type": "string"},   # Modelo que interpreto
        ]
    }
    r = requests.post(f"{INGESTOR_URL}/collection", json=payload, timeout=30)
    print(f"Collection schema: {r.status_code} {r.text[:200]}")


# ─── PASO 5b: Ingestar cada vision_analysis.md como documento ───

def ingest_vision_file(vision_md_path: Path, contract_id: str, domain: str,
                       contract_name: str, source_pdf: str, page_number: int,
                       figure_type: str, vision_model: str,
                       chunk_size: int = 512, chunk_overlap: int = 80) -> dict:
    """
    Ingesta UN archivo .vision_analysis.md al RAG via POST /v1/documents.

    IDENTICO al flujo de ingest_from_manifest.py:
      1. Abre el archivo como binario
      2. Construye el payload JSON con metadata
      3. POST multipart/form-data al ingestor-server
      4. Polling del task_id hasta estado terminal
    """

    # Payload identico al de ingest_from_manifest.py
    metadata = {
        "collection_name": "docs_content",
        "blocking": False,
        "split_options": {
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
        },
        "custom_metadata": [{
            "filename": vision_md_path.name,
            "metadata": {
                "contract_id":   contract_id,
                "domain":        domain,
                "contract_name": contract_name,
                "source_type":   "vision_analysis",   # ← DIFERENCIADOR
                "source_pdf":    source_pdf,
                "source_page":   str(page_number),
                "figure_type":   figure_type,
                "vision_model":  vision_model,
            }
        }],
        "generate_summary": False,
    }

    # POST multipart/form-data — MISMO formato que ingest_from_manifest.py
    with vision_md_path.open("rb") as f:
        files = {
            "documents": (vision_md_path.name, f, "text/plain"),
        }
        data = {"data": json.dumps(metadata, ensure_ascii=False)}
        r = requests.post(
            f"{INGESTOR_URL}/documents",
            files=files,
            data=data,
            timeout=300
        )

    if r.status_code not in (200, 201, 202):
        return {"state": "ERROR", "err": f"HTTP {r.status_code}: {r.text[:200]}"}

    task_id = r.json().get("task_id", "")
    if not task_id:
        return {"state": "ERROR", "err": "No task_id returned"}

    # Polling — MISMO mecanismo que ingest_from_manifest.py
    TERMINAL_OK = {"SUCCESS", "SUCCEEDED", "COMPLETED", "DONE", "FINISHED"}
    TERMINAL_FAIL = {"FAILED", "ERROR"}
    timeout = 300
    start = time.time()

    while time.time() - start < timeout:
        sr = requests.get(f"{INGESTOR_URL}/status", params={"task_id": task_id},
                          timeout=30)
        if sr.status_code == 200:
            state = sr.json().get("state", "UNKNOWN").upper()
            if state in TERMINAL_OK:
                return {"state": "SUCCESS", "task_id": task_id}
            if state in TERMINAL_FAIL:
                err = sr.json().get("result", {}).get("message", "")
                return {"state": "FAILED", "task_id": task_id, "err": err}
        time.sleep(3)

    return {"state": "TIMEOUT", "task_id": task_id}
```

### 3A.5 Como el RAG Server Recupera Texto + Vision Juntos

Una vez ingestadas, las interpretaciones de vision son chunks en la **misma coleccion
`docs_content`** que el texto original. El `rag-server` las recupera automaticamente:

```
FLUJO DE CONSULTA — RAG SERVER CON VISION CHUNKS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Usuario pregunta:
  "¿Que anomalias gravimetricas identifico Carson en el contrato 035/2008?"

1. rag-server recibe POST /v1/generate:
   {
     "messages": [{"role": "user", "content": "¿Que anomalias...?"}],
     "collection_name": "docs_content",
     "enable_citations": true,
     "enable_reranker": true,
     "filter_expr": "contract_id == '035_2008'"  ← Filtra por contrato
   }

2. Embedding de la pregunta via nemoretriever-embedding-ms (2048 dim)

3. Milvus search retorna TOP-K chunks relevantes (k=25 default):
   ┌─────────────────────────────────────────────────────────────┐
   │ Chunk 1: [TEXT] "...anomalia de Bouguer residual muestra    │
   │          valores negativos en el sinclinal..."              │
   │          source_type: "text"                                │
   │          score: 0.89                                        │
   ├─────────────────────────────────────────────────────────────┤
   │ Chunk 2: [VISION] "Mapa de anomalia Bouguer residual...    │  ← NUEVO
   │          anomalia negativa central (-25 a -35 mGal)         │
   │          alineada NNE-SSW, coincide con Sinclinal de Tunja" │
   │          source_type: "vision_analysis"                      │
   │          score: 0.92  ← MAYOR SCORE porque contiene         │
   │                         valores numericos especificos        │
   ├─────────────────────────────────────────────────────────────┤
   │ Chunk 3: [VISION] "Perfil gravimetrico modelado...          │  ← NUEVO
   │          contraste de densidad 0.20 g/cm3, basamento a      │
   │          4-6 km de profundidad"                              │
   │          source_type: "vision_analysis"                      │
   │          score: 0.87                                        │
   ├─────────────────────────────────────────────────────────────┤
   │ Chunk 4: [TEXT] "...el procesamiento incluyo correccion     │
   │          de Bouguer completa..."                             │
   │          source_type: "text"                                │
   │          score: 0.81                                        │
   └─────────────────────────────────────────────────────────────┘

4. Reranker (nemoretriever-ranking-ms) reordena los TOP-K → TOP-10

5. Nemotron-49B genera respuesta CON chunks de texto Y vision:
   "El contrato 035/2008 identifico las siguientes anomalias:
    - Anomalia negativa central de -25 a -35 mGal alineada NNE-SSW,
      coincidente con el eje del Sinclinal de Tunja [1]
    - Anomalia positiva oriental de +5 a +15 mGal en el bloque
      levantado de la Falla de Soapaga [2]
    - Gradiente fuerte >5 mGal/km marcando el frente de
      cabalgamiento de la Cordillera Oriental [2]
    El contraste de densidad estimado es de 0.20-0.25 g/cm3 [3]"

   ↑ SIN vision, esta respuesta solo diria:
     "Se identificaron anomalias de Bouguer residual en el area
      del sinclinal" (sin valores numericos, sin orientaciones)
```

### 3A.6 Script Orquestador Completo: run_vision_pipeline.sh

```bash
#!/bin/bash
# run_vision_pipeline.sh — Orquesta la Capa 2 completa para un contrato o lote
#
# Uso:
#   bash run_vision_pipeline.sh --contract-id 035_2008 \
#     --domain onshore_geophysics \
#     --source-dir /mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON \
#     --output-dir /home/user/ingesta/vision_staging/035_2008
#
# Uso batch:
#   bash run_vision_pipeline.sh --contracts-file config/contracts_320.txt

set -euo pipefail

SCRIPTS_DIR="/home/user/ingesta/scripts"
VISION_STAGING="/home/user/ingesta/vision_staging"
VISION_LOGS="/home/user/ingesta/logs/vision"
INGESTOR_URL="http://localhost:8082/v1"

# ─── PASO 1: Extraer figuras ───
echo "[$(date)] PASO 1: Extrayendo figuras de PDFs..."
python3 "${SCRIPTS_DIR}/extract_pdf_images.py" \
    --source-dir "${SOURCE_DIR}" \
    --output-dir "${VISION_STAGING}/${CONTRACT_ID}/images" \
    --contract-id "${CONTRACT_ID}" \
    --domain "${DOMAIN}" \
    --manifest "${VISION_STAGING}/${CONTRACT_ID}/figures_manifest.csv"

TOTAL_FIGURES=$(wc -l < "${VISION_STAGING}/${CONTRACT_ID}/figures_manifest.csv")
echo "[$(date)] Extraidas ${TOTAL_FIGURES} figuras"

# ─── PASO 2: Clasificar por prioridad ───
echo "[$(date)] PASO 2: Clasificando figuras por prioridad..."
python3 "${SCRIPTS_DIR}/classify_images.py" \
    --manifest "${VISION_STAGING}/${CONTRACT_ID}/figures_manifest.csv" \
    --output "${VISION_STAGING}/${CONTRACT_ID}/classified_manifest.csv"

# ─── PASO 3: Enviar a modelos cloud (batch API) ───
echo "[$(date)] PASO 3: Interpretando con modelos cloud..."
python3 "${SCRIPTS_DIR}/interpret_images_cloud.py" \
    --manifest "${VISION_STAGING}/${CONTRACT_ID}/classified_manifest.csv" \
    --output-dir "${VISION_STAGING}/${CONTRACT_ID}/analyses" \
    --contract-id "${CONTRACT_ID}" \
    --domain "${DOMAIN}" \
    --use-batch-api \
    --log "${VISION_LOGS}/${CONTRACT_ID}_vision_$(date +%Y%m%d_%H%M%S).log"

# ─── PASO 4: Generar .vision_analysis.md ───
echo "[$(date)] PASO 4: Generando archivos vision_analysis.md..."
python3 "${SCRIPTS_DIR}/generate_vision_md.py" \
    --analyses-dir "${VISION_STAGING}/${CONTRACT_ID}/analyses" \
    --output-dir "${VISION_STAGING}/${CONTRACT_ID}/staged" \
    --contract-id "${CONTRACT_ID}" \
    --domain "${DOMAIN}" \
    --manifest "${VISION_STAGING}/${CONTRACT_ID}/vision_manifest.csv"

# ─── PASO 5: Ingestar al RAG NIM via POST /v1/documents ───
echo "[$(date)] PASO 5: Ingesta de vision_analyses al RAG..."
python3 "${SCRIPTS_DIR}/ingest_vision_analyses.py" \
    --manifest "${VISION_STAGING}/${CONTRACT_ID}/vision_manifest.csv" \
    --collection docs_content \
    --chunk-size 512 \
    --chunk-overlap 80 \
    --enable-custom-metadata \
    --log "${VISION_LOGS}/${CONTRACT_ID}_ingest_$(date +%Y%m%d_%H%M%S).csv"

echo "[$(date)] Pipeline de vision completado para ${CONTRACT_ID}"
```

### 3A.7 Diagrama de Integracion Completa con el Stack NVIDIA

```
INTEGRACION VISION ↔ NVIDIA RAG BLUEPRINT v2.3.0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                    /mnt/FDATA/F-DATA-PDF/ORGANIZADO_{contract}/
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
              *.content.md                    INF/*.pdf
              (texto extraido)                (informes con figuras)
                    │                               │
                    ▼                               ▼
        ┌───────────────────┐          ┌────────────────────────┐
        │ generate_staging  │          │ extract_pdf_images.py  │
        │ .py               │          │ (PyMuPDF local)        │
        │ → staged .txt     │          │ → page_NNN.png         │
        │ + manifest.csv    │          │ + figures_manifest.csv │
        └────────┬──────────┘          └────────┬───────────────┘
                 │                               │
                 │                               ▼
                 │                    ┌────────────────────────┐
                 │                    │ classify_images.py     │
                 │                    │ alta → Opus 4.6        │
                 │                    │ media → GPT-5.2        │
                 │                    │ baja → omitir          │
                 │                    └────────┬───────────────┘
                 │                               │
                 │                               ▼
                 │                    ┌────────────────────────────┐
                 │                    │ interpret_images_cloud.py  │
                 │                    │                            │
                 │                    │ ┌──────────┐ ┌──────────┐ │
                 │                    │ │Claude    │ │GPT-5.2   │ │
                 │                    │ │Opus 4.6  │ │(OpenAI)  │ │
                 │                    │ │(Anthropic│ │          │ │
                 │                    │ │Batch API)│ │Batch API │ │
                 │                    │ └────┬─────┘ └────┬─────┘ │
                 │                    │      │            │       │
                 │                    │      ▼            ▼       │
                 │                    │  interpretacion textual   │
                 │                    └────────┬─────────────────┘
                 │                               │
                 │                               ▼
                 │                    ┌────────────────────────┐
                 │                    │ generate_vision_md.py  │
                 │                    │ → *.vision_analysis.md │
                 │                    │   con header YAML      │
                 │                    └────────┬───────────────┘
                 │                               │
                 ▼                               ▼
        ┌─────────────────────────────────────────────────────┐
        │              POST /v1/documents                      │
        │              (ingestor-server:8082)                   │
        │                                                      │
        │  files: {"documents": (filename, file, "text/plain")}│
        │  data:  {"data": json.dumps({                        │
        │           "collection_name": "docs_content",         │
        │           "blocking": false,                         │
        │           "split_options": {                         │
        │             "chunk_size": 512,                       │
        │             "chunk_overlap": 80                      │
        │           },                                         │
        │           "custom_metadata": [{                      │
        │             "filename": "..._vision.md",             │
        │             "metadata": {                            │
        │               "contract_id": "035_2008",             │
        │               "domain": "onshore_geophysics",        │
        │               "source_type": "vision_analysis", ← ★ │
        │               "source_pdf": "INF/.../informe.pdf",   │
        │               "vision_model": "claude-opus-4-6"      │
        │             }                                        │
        │           }]                                         │
        │         })}                                          │
        └───────────────────────┬──────────────────────────────┘
                                │
                                ▼
        ┌─────────────────────────────────────────────────┐
        │  NV-Ingest Pipeline (automatico, sin cambios)    │
        │                                                  │
        │  1. Recibe .md como texto plano                  │
        │  2. NO necesita OCR (ya es texto)                │
        │  3. Chunking: 512 tokens, overlap 80             │
        │  4. Embedding: NV-EmbedQA-1B-v2 (2048 dim)      │
        │  5. Store: Milvus docs_content collection        │
        │     con metadata contract_id + source_type       │
        └───────────────────────┬──────────────────────────┘
                                │
                                ▼
        ┌─────────────────────────────────────────────────┐
        │  MILVUS — docs_content collection                │
        │                                                  │
        │  Chunks de TEXTO (source_type = "text"):         │
        │    ~600,000 chunks de *.content.md               │
        │                                                  │
        │  Chunks de VISION (source_type = "vision"):      │
        │    ~200,000 chunks de *.vision_analysis.md       │
        │                                                  │
        │  TOTAL: ~800,000 chunks con embeddings 2048-dim  │
        │                                                  │
        │  Filtros disponibles en queries:                  │
        │    filter_expr: "contract_id == '035_2008'"       │
        │    filter_expr: "source_type == 'vision_analysis'"│
        │    filter_expr: "domain == 'seismic_acquisition'" │
        └─────────────────────────────────────────────────┘
```

### 3A.8 Verificacion: Query de Prueba Antes/Despues de Vision

```bash
# ─── TEST A: Sin chunks de vision (solo texto OCR) ───
curl -s -X POST http://localhost:8081/v1/generate \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role":"user","content":"¿Que anomalias de Bouguer identifico Carson y cuales son sus valores en mGal?"}],
    "collection_name": "docs_content",
    "enable_citations": true,
    "enable_reranker": true,
    "filter_expr": "contract_id == '\''035_2008'\'' and source_type == '\''text'\''"
  }' > /tmp/test_A_sin_vision.txt

# ─── TEST B: Con chunks de vision (texto + interpretaciones) ───
curl -s -X POST http://localhost:8081/v1/generate \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role":"user","content":"¿Que anomalias de Bouguer identifico Carson y cuales son sus valores en mGal?"}],
    "collection_name": "docs_content",
    "enable_citations": true,
    "enable_reranker": true,
    "filter_expr": "contract_id == '\''035_2008'\''"
  }' > /tmp/test_B_con_vision.txt

# ─── Comparar respuestas ───
# Test A (sin vision): "Se identificaron anomalias de Bouguer residual"
#   → Respuesta generica, sin valores numericos, sin orientaciones
#
# Test B (con vision): "Anomalia negativa central de -25 a -35 mGal
#   alineada NNE-SSW en el Sinclinal de Tunja, anomalia positiva
#   oriental de +5 a +15 mGal en bloque Falla de Soapaga,
#   gradiente >5 mGal/km en frente de cabalgamiento"
#   → Valores exactos, orientaciones, correlacion con estructuras
```

### 3A.9 Resumen de la Integracion

```
QUE SE MODIFICA EN EL STACK NVIDIA          QUE NO SE MODIFICA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━          ━━━━━━━━━━━━━━━━━━

★ NADA del stack NVIDIA se modifica.        ✓ rag-server (8081)
  Los 16 contenedores Docker permanecen     ✓ ingestor-server (8082)
  identicos. Solo se agregan scripts        ✓ NV-Ingest pipeline
  EXTERNOS que:                             ✓ PaddleOCR
                                            ✓ page/graphic/table NIMs
1. Extraen figuras de PDFs (PyMuPDF)        ✓ Nemotron-49B LLM
2. Las interpretan via cloud (Opus/GPT)     ✓ NV-EmbedQA-1B embedding
3. Generan .md con interpretaciones         ✓ NV-RerankQA-1B reranker
4. Las ingestan via el MISMO endpoint       ✓ Milvus (colecciones)
   POST /v1/documents que ya existe         ✓ MinIO (object storage)
                                            ✓ Redis (task queue)
El stack ve los vision_analysis.md como
documentos de texto normales — los          La UNICA adicion es el campo
procesa, embebe y almacena igual que        "source_type" en custom_metadata
cualquier *.content.md.                     para poder filtrar/medir impacto.
```

---

## 4. CAPA 3: EVALUACION AVANZADA CON MODELOS DE REFERENCIA

### 4.1 Objetivo

Medir la **capacidad real del LLM NIM RAG local** (Nemotron-49B) usando modelos
de referencia de clase mundial (Claude Opus 4.6, GPT-5.2) como **jueces expertos**.

Esto permite:
- Cuantificar el delta entre scoring automatico y scoring experto
- Identificar debilidades sistematicas del NIM por dominio
- Medir el impacto de la Capa 2 (vision) en la calidad RAG
- Establecer benchmarks para futuras mejoras del pipeline

### 4.2 Metodologia de Evaluacion en 3 Niveles

```
NIVELES DE EVALUACION — PIRAMIDE DE CALIDAD
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

NIVEL 1: Evaluacion Automatica (cada contrato, ~72 preguntas/dominio)
─────────────────────────────────────────────────────────────────────
  Ejecutor: Script consulta_nim_avanzadas_v3.py (automatizado)
  Metricas: 5 dimensiones (exactitud, citas, cobertura, alucinacion, completitud)
  Keywords: Verificacion automatica contra MATRIX de criterios
  Umbral: Segun dominio (30% generico — 70% geof. aerea)
  Decision: pass → Nivel 2 | fail → re-ingestar

NIVEL 2: Evaluacion por Modelo de Referencia (muestreo 20%)
─────────────────────────────────────────────────────────────
  Ejecutor: Claude Opus 4.6 o GPT-5.2 como juez experto
  Muestra: 20% de contratos por dominio (minimo 2 por dominio)
  Preguntas: Las mismas del Nivel 1 + 5 preguntas adicionales criticas
  Evaluacion:
    - Recibe la pregunta original + respuesta del NIM + documentos fuente
    - Evalua: exactitud factual, calidad de citas, alucinaciones
    - Verifica que las citas provengan del contrato correcto
    - Score experto en las 5 dimensiones
  Decision: delta > 15 pts vs auto → revisar todo el dominio

NIVEL 3: Evaluacion Comparativa NIM-solo vs NIM+Vision (muestreo 10%)
───────────────────────────────────────────────────────────────────────
  Ejecutor: Opus 4.6 como juez + comparador
  Muestra: 10% de contratos, SOLO preguntas que involucran imagenes
  Metodologia A/B:
    - Consulta A: Al NIM RAG SIN interpretaciones de vision
    - Consulta B: Al NIM RAG CON interpretaciones de vision
    - Opus 4.6 evalua ambas respuestas, asigna score, identifica delta
  Metricas adicionales:
    - Delta de score con/sin vision por tipo de imagen
    - Reduccion de alucinaciones con vision
    - Cobertura tematica ganada por vision
```

### 4.3 Metricas de Capacidad del LLM NIM RAG

```
DASHBOARD DE METRICAS — LLM NIM RAG
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

A. METRICAS DE INGESTA (por contrato y global)
   ├── Tasa de ingesta exitosa (%)
   ├── Archivos fallidos por tipo (pdf/md/json)
   ├── Chunks generados por coleccion
   ├── Tiempo de ingesta por contrato
   └── Cobertura de vision (% PDFs con interpretacion)

B. METRICAS DE CALIDAD RAG (por dominio y contrato)
   ├── Score total ponderado (formula 5 dimensiones)
   ├── Exactitud factual (% keywords correctas)
   ├── Fidelidad de citas (% citas del contrato correcto)
   ├── Cobertura tematica (% sub-preguntas respondidas)
   ├── Riesgo de alucinacion (% contenido no soportado)
   ├── Completitud de respuesta (% informacion esperada)
   └── Delta auto vs experto (calibracion del scorer)

C. METRICAS DE IMPACTO VISION (A/B testing)
   ├── Score SIN vision (baseline)
   ├── Score CON vision (tratamiento)
   ├── Delta absoluto y relativo
   ├── Tipos de imagen con mayor impacto
   └── ROI: costo vision / ganancia de score

D. METRICAS COMPARATIVAS (NIM vs Modelos Cloud)
   ├── Score NIM local (Nemotron-49B)
   ├── Score Opus 4.6 directo (sin RAG, con documentos)
   ├── Score GPT-5.2 directo (sin RAG, con documentos)
   ├── Gap de capacidad NIM vs cloud
   └── Analisis: que preguntas el NIM NO puede responder

E. METRICAS OPERACIONALES
   ├── Latencia promedio por consulta (seg)
   ├── Throughput de ingesta (docs/hora)
   ├── Uso GPU (VRAM, compute %)
   ├── Errores por hora (timeout, OOM, etc.)
   └── Disponibilidad del stack (uptime %)

FORMULA DE SCORE PONDERADO (ajustada):
  score = 0.30 × exactitud
        + 0.20 × citas_correctas (del contrato consultado)
        + 0.20 × cobertura_tematica
        + 0.15 × (100 - riesgo_alucinacion)
        + 0.15 × completitud

GRADOS DE CALIDAD POR CONTRATO:
  A+ : score >= 85%  — Excelente, listo para produccion
  A  : score >= 75%  — Bueno, apto con observaciones menores
  B  : score >= 60%  — Aceptable, requiere mejoras focalizadas
  C  : score >= 40%  — Insuficiente, re-ingestar con ajustes
  D  : score <  40%  — Fallo, revision manual obligatoria
```

### 4.4 Protocolo de Test Avanzado por Dominio

Para cada dominio, el protocolo de test incluye:

```
PROTOCOLO DE EVALUACION AVANZADA — POR DOMINIO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Para cada dominio (8 dominios x N contratos):

FASE T1: Auto-evaluacion (TODOS los contratos)
  Ejecutar: consulta_nim_avanzadas_v4.py --domain {domain} --contract {id}
  Input: Banco de preguntas del dominio (5-20 preguntas)
  Output: {contract_id}_autoeval_v4.json
  Criterio: score_auto >= umbral_dominio → PASS → Fase T2 (muestra)
            score_auto <  umbral_dominio → FAIL → re-ingestar

FASE T2: Evaluacion experta (MUESTRA 20%)
  Ejecutar: evaluate_with_expert.py --model opus-4-6 --contract {id}
  Input: Respuestas del NIM + documentos fuente del contrato
  Proceso:
    1. Para cada pregunta:
       a. Obtener respuesta del NIM RAG local
       b. Enviar a Opus 4.6: pregunta + respuesta_NIM + docs_fuente
       c. Opus 4.6 evalua: exactitud, citas, cobertura, alucinacion, completitud
       d. Opus 4.6 genera: score_experto + justificacion + errores detectados
    2. Calcular delta_medio = mean(score_auto - score_experto)
    3. Si delta_medio > 15: ALERTA → evaluar resto del dominio
  Output: {contract_id}_experteval_{model}.json

FASE T3: Test A/B vision (MUESTRA 10%, solo preguntas con imagenes)
  Ejecutar: ab_test_vision.py --contract {id} --judge opus-4-6
  Proceso:
    1. Seleccionar preguntas que involucran imagenes (4+ por contrato)
    2. Consulta A: NIM RAG sin filter source_type (incluye vision)
       Consulta B: NIM RAG con filter source_type!="vision_analysis"
    3. Opus 4.6 evalua ambas respuestas en ciego (no sabe cual es cual)
    4. Registrar: score_A, score_B, delta, preferencia del juez
  Output: {contract_id}_ab_vision.json

FASE T4: Benchmark comparativo (5 contratos representativos)
  Ejecutar: benchmark_nim_vs_cloud.py --contract {id}
  Proceso:
    1. Para 10 preguntas clave del contrato:
       a. Respuesta NIM RAG local (Nemotron-49B)
       b. Respuesta Opus 4.6 directa (con documentos fuente completos)
       c. Respuesta GPT-5.2 directa (con documentos fuente completos)
    2. Tercer modelo (el no usado) evalua las 3 respuestas
    3. Ranking: cloud vs NIM por dimension
  Output: benchmark_{contract_id}_comparativo.json
```

---

## 5. IMPLEMENTACION: SCRIPTS Y COMPONENTES

### 5.1 Nuevos Scripts Requeridos

```
MAPA DE SCRIPTS — PLAN AVANZADO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

scripts/
├── EXISTENTES (mantener + modificar):
│   ├── generate_staging.py          +--contract-id, +--domain, +--filter-ext
│   ├── ingest_from_manifest.py      +custom_metadata, +source_type
│   ├── consulta_nim_avanzadas_035_v3.py  (base para v4 generico)
│   └── run_piloto.sh               +--oleada, +--tier
│
├── NUEVOS — CAPA 1 (Ingesta base):
│   ├── classify_contracts_v2.py     Clasificador para 320 dirs (ampliado)
│   ├── normalize_tier2.py           Normalizador Tier 2
│   ├── orchestrate_oleadas.py       Orquestador por oleadas (no secuencial)
│   ├── filter_files.py              Filtro inteligente por extension/tipo
│   └── run_batch_320.sh             Ejecutar batch completo 320 contratos
│
├── NUEVOS — CAPA 2 (Vision):
│   ├── extract_pdf_images.py        Extraer paginas con figuras de PDFs
│   ├── classify_images.py           Clasificar figuras por prioridad
│   ├── interpret_images_cloud.py    Enviar a Opus/GPT y generar .vision_analysis.md
│   ├── ingest_vision_analyses.py    Ingestar interpretaciones al RAG
│   └── run_vision_pipeline.sh       Orquestador de vision completo
│
├── NUEVOS — CAPA 3 (Evaluacion):
│   ├── consulta_nim_avanzadas_v4.py Evaluacion automatica generica (todos dominios)
│   ├── evaluate_with_expert.py      Evaluacion experta via Opus/GPT
│   ├── ab_test_vision.py            Test A/B con/sin vision
│   ├── benchmark_nim_vs_cloud.py    Benchmark NIM vs modelos cloud
│   ├── generate_dashboard.py        Generar metricas consolidadas
│   └── run_evaluacion_completa.sh   Orquestador de evaluacion
│
└── config/
    ├── domains_v2.json              8 dominios + ontologias + umbrales
    ├── vision_prompts/              Prompts de vision por dominio (8)
    │   ├── seismic_vision.txt
    │   ├── geophysics_vision.txt
    │   ├── cartography_vision.txt
    │   └── ...
    ├── model_routing.json           Opus vs GPT por tipo de tarea
    ├── evaluation_questions/        Bancos de preguntas por dominio (8)
    │   ├── seismic_20q.json
    │   ├── geophysics_20q.json
    │   └── ...
    └── contracts_320.txt            Lista completa de 320 directorios
```

### 5.2 Flujo de Datos Completo

```
FLUJO DE DATOS — END TO END
━━━━━━━━━━━━━━━━━━━━━━━━━━━

/mnt/RepositorioGG/Contratos VT/     /mnt/FDATA/F-DATA-PDF/
        (399 contratos originales)           (320 dirs ORGANIZADO)
                │                                    │
                │                                    │
                ▼                                    ▼
        ┌───────────────┐                   ┌───────────────┐
        │ Tier 3 (79)   │                   │ classify_     │
        │ → organizar   │                   │ contracts_v2  │
        │ → F-DATA-PDF  │                   │ .py           │
        └───────┬───────┘                   └───────┬───────┘
                │                                    │
                ▼                                    ▼
        ┌───────────────────────────────────────────────────┐
        │            filter_files.py                         │
        │  Excluir: TIF, JPG, PNG, LAS binarios, ZIP        │
        │  Separar: PDFs de informes → Capa 2 (vision)      │
        │  Pasar:   *.content.md, *.metadata.json → Capa 1  │
        └───────────┬───────────────────┬───────────────────┘
                    │                   │
          ┌────────▼────────┐ ┌────────▼────────┐
          │ CAPA 1          │ │ CAPA 2          │
          │ generate_       │ │ extract_pdf_    │
          │ staging.py      │ │ images.py       │
          │ → manifest      │ │ → page images   │
          │ → ingest_from_  │ │ → classify_     │
          │    manifest.py  │ │    images.py    │
          │ → Milvus        │ │ → interpret_    │
          │   docs_content  │ │    images_      │
          │   (text chunks) │ │    cloud.py     │
          └────────┬────────┘ │ → *.vision_     │
                   │          │    analysis.md  │
                   │          │ → ingest_vision │
                   │          │    _analyses.py │
                   │          │ → Milvus        │
                   │          │   docs_content  │
                   │          │   (vision       │
                   │          │    chunks)      │
                   │          └────────┬────────┘
                   │                   │
                   ▼                   ▼
          ┌────────────────────────────────────┐
          │         MILVUS (docs_content)       │
          │  text chunks + vision chunks        │
          │  con metadata: contract_id, domain, │
          │  source_type [text|vision]          │
          └──────────────┬─────────────────────┘
                         │
                         ▼
          ┌────────────────────────────────────┐
          │         CAPA 3: EVALUACION          │
          │  Nivel 1: Auto (v4 script)          │
          │  Nivel 2: Experto (Opus/GPT juez)   │
          │  Nivel 3: A/B vision                │
          │  Nivel 4: Benchmark NIM vs cloud    │
          └────────────────────────────────────┘
```

---

## 6. CRONOGRAMA DE EJECUCION

```
CRONOGRAMA — INGESTA AVANZADA 320 CONTRATOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

SEMANA 1: Preparacion e infraestructura
─────────────────────────────────────────
  Dia 1:   classify_contracts_v2.py — clasificar 320 dirs
  Dia 1:   filter_files.py — implementar filtro inteligente
  Dia 2:   Modificar generate_staging.py + ingest_from_manifest.py
  Dia 2:   Configurar domains_v2.json con 320 contratos
  Dia 3:   extract_pdf_images.py — extraer figuras de PDFs
  Dia 3-4: classify_images.py — clasificar figuras por prioridad
  Dia 4-5: interpret_images_cloud.py — pipeline de vision
  Dia 5:   Dry-run de Oleada 1 (staging sin ingesta)

SEMANA 2: Oleadas 1 y 2 + Vision
──────────────────────────────────
  Dia 1-2: OLEADA 1 — Ingesta 40 contratos Tier 1 alto impacto (~80K docs)
  Dia 2-3: Vision Oleada 1 — Interpretar figuras de 40 contratos via cloud
  Dia 3:   Ingestar vision_analyses de Oleada 1
  Dia 3-4: OLEADA 2 — Ingesta 40 contratos Tier 1 restante (~40K docs)
  Dia 4-5: Vision Oleada 2 + auto-evaluacion Oleada 1

SEMANA 3: Oleada 3 + Evaluacion experta
─────────────────────────────────────────
  Dia 1:   normalize_tier2.py — normalizar Tier 2 dominios prioritarios
  Dia 1-3: OLEADA 3 — Ingesta 80 contratos Tier 2 prioritarios
  Dia 3-4: Vision Oleada 3
  Dia 4:   Evaluacion experta (Nivel 2) — muestra 20% Oleadas 1-2
  Dia 5:   Analisis de resultados, ajustes de parametros

SEMANA 4: Oleada 4 + Evaluacion completa
──────────────────────────────────────────
  Dia 1-3: OLEADA 4 — Ingesta 160 contratos Tier 2 restantes
  Dia 3-4: Vision Oleada 4
  Dia 4:   Test A/B vision (Nivel 3) — muestra 10%
  Dia 5:   Benchmark NIM vs Cloud (Nivel 4) — 5 contratos

SEMANA 5: Consolidacion y reporte
───────────────────────────────────
  Dia 1-2: Re-ingesta de contratos con grado C o D
  Dia 2-3: Evaluacion final de contratos re-ingestados
  Dia 3-4: Generar dashboard de metricas consolidado
  Dia 5:   Reporte final + entrega

BUFFER: Semana 6 (contingencia para Tier 3 y re-ingestas)
```

---

## 7. ANALISIS: ¿CARGAR TODOS LOS ARCHIVOS APORTA AL MODELO?

### 7.1 Evidencia del Piloto

La experiencia del piloto (8 contratos, Feb 14-18) demuestra empiricamente que **NO**:

```
ANALISIS DE VALOR POR TIPO DE ARCHIVO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CT 035_2008 (7,324 archivos):
  *.content.md (informes):  3,200 archivos → ALTO valor RAG
  *.tif (imagenes raster):  2,100 archivos → NULO valor RAG textual
  *.jpg (fotos/figuras):    1,400 archivos → NULO valor RAG textual
  *.las (registros pozo):     609 archivos → BAJO valor (solo metadata)
  otros:                       15 archivos → VARIABLE

  Si se hubieran filtrado TIF+JPG:
    - 3,500 archivos menos en pipeline (-48%)
    - Misma calidad RAG textual (score 84.75% se mantiene)
    - 1,063 fallas evitadas (todas eran TIF/JPG)
    - Tiempo ahorrado: ~4 horas

CT 060_2005 (8,509 archivos):
  Tasa ingesta: 38.3% (5,246 fallas)
  Mayoria de fallas: archivos con espacios en nombres + imagenes
  Si se filtraran imagenes: tasa subiria a ~75-80%
```

### 7.2 Recomendacion

```
DECISION: INGESTA SELECTIVA + VISION SEPARADA
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

NO cargar todos los archivos al pipeline NV-Ingest.
SI procesar las imagenes por separado via Capa 2.

Razon:
  1. NV-Ingest + PaddleOCR extrae texto de imagenes pero el resultado
     es ruido (coordenadas de pixeles, etiquetas parciales, etc.)
  2. Los archivos imagen consumen ~50% del tiempo de ingesta
     pero aportan <5% del valor RAG textual
  3. Las imagenes SI contienen informacion critica (40% del contenido
     tecnico) pero requieren INTERPRETACION, no OCR

Estrategia optima:
  Capa 1 (local, NV-Ingest):  Solo *.content.md, *.metadata.json, GIS/*.md
  Capa 2 (cloud, Opus/GPT):   Figuras criticas de informes PDF → vision_analysis.md
  Resultado: Mejor calidad RAG con MENOR tiempo y costo de ingesta
```

---

## 8. ESTIMACIONES DE VOLUMEN Y COSTO

```
ESTIMACIONES — INGESTA COMPLETA 320 CONTRATOS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CAPA 1 — INGESTA BASE (LOCAL):
  Archivos a ingestar:           ~120,000 (post-filtro)
  Chunks estimados:              ~600,000
  Tiempo de ingesta:             ~80-120 horas (5 oleadas)
  Costo: $0 (infraestructura local existente)

CAPA 2 — VISION (CLOUD):
  PDFs de informes a procesar:   ~15,000-25,000
  Paginas con figuras:           ~100,000-150,000
  Figuras a interpretar:         ~100,000 (excl. baja prioridad)
  Vision analyses generados:     ~100,000 *.vision_analysis.md
  Costo estimado:                ~$600-1,800 USD (con optimizaciones)
  Tiempo: ~5-7 dias (batch paralelo)

CAPA 3 — EVALUACION (CLOUD):
  Preguntas auto (Nivel 1):     ~72 × 320 = ~23,000 consultas al NIM
  Preguntas experto (Nivel 2):  ~72 × 64 = ~4,600 evaluaciones cloud
  Tests A/B vision (Nivel 3):   ~4 × 32 = ~128 pares de evaluacion
  Benchmark (Nivel 4):          10 × 5 × 3 = 150 respuestas comparadas
  Costo estimado:                ~$200-400 USD
  Tiempo: ~3-5 dias

RESUMEN DE COSTOS:
  ┌────────────────┬─────────────┬──────────────┐
  │ Componente     │ Costo (USD) │ Tiempo       │
  ├────────────────┼─────────────┼──────────────┤
  │ Capa 1 (local) │ $0          │ ~120 horas   │
  │ Capa 2 (cloud) │ $600-1,800  │ ~7 dias      │
  │ Capa 3 (cloud) │ $200-400    │ ~5 dias      │
  │ TOTAL          │ $800-2,200  │ ~5 semanas   │
  └────────────────┴─────────────┴──────────────┘

  Para 320 contratos del BIEN de la ANH, el costo cloud total
  es marginal comparado con el valor de tener un RAG de alta
  calidad sobre el repositorio tecnico completo.
```

---

## 9. RIESGOS Y MITIGACIONES

| # | Riesgo | Probabilidad | Impacto | Mitigacion |
|---|--------|:----------:|:------:|------------|
| R1 | APIs cloud no disponibles o rate-limited | Media | Alto | Usar Batch API, implementar cola con retries, tener ambos proveedores |
| R2 | Costo cloud excede presupuesto | Baja | Alto | Batch API 50% descuento, filtrado agresivo, monitoreo de gasto en tiempo real |
| R3 | Interpretaciones de vision con alucinaciones | Media | Medio | Prompt estricto "no inventar datos", validacion cruzada con texto existente |
| R4 | Tier 2 no normalizable (formatos muy irregulares) | Media | Alto | Clasificar en 3 sub-tiers, cola de excepciones manuales |
| R5 | OOM en GPU con 600K chunks en Milvus | Baja | Alto | Monitoreo VRAM, indices optimizados, purgar colecciones de prueba |
| R6 | Clasificacion incorrecta en 320 contratos | Media | Medio | Validar muestra de 30 contratos manualmente, ajustar keywords |
| R7 | Tiempo de ingesta excede 5 semanas | Media | Medio | Paralelizar oleadas, nohup con reanudacion, incrementar concurrencia |
| R8 | Inter-contrato contamination en RAG | Alta | Alto | Mandatory filter_expr por contract_id en TODAS las consultas |
| R9 | PyMuPDF no detecta todas las figuras | Media | Bajo | Heuristica complementaria por texto ("Figura", "Fig.", "Mapa") |
| R10 | Delta auto vs experto > 15 pts | Alta | Medio | Calibrar keywords del MATRIX con resultados expertos del piloto |

---

## 10. CRITERIOS DE EXITO

```
CRITERIOS DE EXITO — PLAN AVANZADO
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. COBERTURA DE CONTRATOS:
   ✓ >= 300 de 320 contratos ORGANIZADO ingestados exitosamente
   ✓ >= 95% tasa de ingesta para Tier 1 (post-filtro)
   ✓ >= 80% tasa de ingesta para Tier 2 (post-normalizacion)

2. CALIDAD RAG BASE (Capa 1):
   ✓ Score auto promedio >= 70% en Tier 1
   ✓ Score auto promedio >= 50% en Tier 2
   ✓ Score experto >= 75% en muestra del 20%

3. IMPACTO VISION (Capa 2):
   ✓ >= 50,000 figuras interpretadas via cloud
   ✓ Delta score con vision >= +10 pts en preguntas con imagenes
   ✓ Reduccion de alucinacion >= 5 pts con vision

4. EVALUACION (Capa 3):
   ✓ Delta auto vs experto <= 10 pts (calibracion mejorada)
   ✓ >= 80% contratos con grado A o B
   ✓ <= 5% contratos con grado D

5. OPERACIONAL:
   ✓ Pipeline ejecutable end-to-end con un solo comando por oleada
   ✓ Dashboard de metricas generado automaticamente
   ✓ Logs completos y trazables por contrato
   ✓ Costo cloud <= $2,200 USD total
```

---

## 11. ENTREGABLES

| # | Entregable | Formato | Destino |
|---|-----------|---------|---------|
| E1 | 320 contratos ingestados en Milvus | 4 colecciones vectoriales | serverbien:19530 (Milvus) |
| E2 | ~100,000 interpretaciones de figuras | *.vision_analysis.md | ingesta/vision_analyses/{contract_id}/ |
| E3 | Dashboard de metricas por contrato | dashboard_YYYYMMDD.html + .json | ingesta/reports/ |
| E4 | Evaluacion experta (muestra 20%) | *_experteval.json | ingesta/logs/evaluacion/ |
| E5 | Test A/B vision (muestra 10%) | *_ab_vision.json | ingesta/logs/evaluacion/ |
| E6 | Benchmark NIM vs Cloud (5 contratos) | benchmark_comparativo.json | ingesta/logs/evaluacion/ |
| E7 | Reporte ejecutivo final | reporte_final_YYYYMMDD.md | ingesta/Documentos/ |
| E8 | Scripts reproducibles | 15+ scripts Python + 5 shell | ingesta/scripts/ |
| E9 | Configuracion de 8 agentes de dominio | *.json | ingesta/config/agents/ |

---

## 12. RESUMEN EJECUTIVO

Este plan avanzado supera las estrategias anteriores en tres dimensiones fundamentales:

1. **Escala:** De 26 directorios a **320 contratos** (x12), cubriendo el repositorio
   completo de F-DATA-PDF.

2. **Calidad:** La Capa 2 (vision con Opus 4.6 / GPT-5.2) resuelve la **brecha critica
   de imagenes** que causaba scores de 35-48% en preguntas con figuras. Se estima un
   incremento de **+10-30 pts** en preguntas basadas en imagenes.

3. **Rigor:** La Capa 3 (evaluacion avanzada) reemplaza el scoring auto-referencial con
   **evaluacion experta externa**, test A/B controlado y benchmark comparativo contra
   modelos de clase mundial.

El costo total estimado de $800-2,200 USD para procesar los 320 contratos del BIEN
es marginal comparado con el valor de tener un sistema RAG de alta calidad sobre
el patrimonio tecnico geocientifco de la ANH Colombia.

---

*Documento generado el 2026-02-18 — Equipo Tecnico BIEN*
*Asistido por Claude Opus 4.6*
