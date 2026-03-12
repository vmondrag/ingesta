# EVALUACION EXPERTA GEOLOGICA - LLM NIM RAG (Nemotron-Super-49B)
# Contrato 060/2005 ANH - BGP Inc. Sucursal Colombia
## Test v3 - 20 Preguntas Experto Geologo - Programa Sismico CHOCO 2D 2005

**Fecha evaluacion:** 2026-02-17
**Modelo evaluado:** nvidia/llama-3.3-nemotron-super-49b-v1.5
**Pipeline RAG:** NVIDIA NIM (Milvus + NV-EmbedQA-1B + NV-RerankQA-1B)
**Colecciones:** docs_content, gis_metadata, well_logs
**Evaluador:** Analisis experto geologo (Claude Opus 4.6)
**Documentos fuente verificados:** Informe Geologico Final CHOCO 2D, Data Processing Report (BGP CNPC Houston), Contrato 060/2005, ECO 060, Otrosi No.1, Contrato Adicional No. 01, Informes EPIS066-1255/3000, Reporte Bioestratigrafico PALEOSEDES LTDA

---

## 0. HALLAZGO CRITICO BLOQUEANTE: DATOS DEL CONTRATO 060 NO INGESTADOS EN RAG

**SEVERIDAD: CRITICA / BLOQUEANTE**

> **Los documentos del Contrato 060/2005 (Programa Sismico CHOCO 2D 2005) NO estan presentes en la coleccion `docs_content` del pipeline RAG.**

**Evidencia:**
1. Busqueda directa via API RAG retorna documentos de **otros contratos**: ESET.pdf (APN), Corito, Simon, Macarena 2D, Llanos 10.
2. **0/200 citas** corresponden a documentos del Contrato 060/2005.
3. El staging existe en `/home/user/ingesta/staging/060_2005/docs_content/` con 8,509 archivos, pero NUNCA fueron cargados al ingestor NIM.

**Consecuencia:** Las 20 respuestas se basan en datos de OTROS contratos. Los scores automaticos (77.33%) son **enganosos**.

**Recomendacion inmediata:** Ingestar los 8,509 documentos y re-ejecutar el test v3.

---

## 1. RESUMEN EJECUTIVO

| Metrica | Automatica | Experta | Nota |
|---------|-----------|---------|------|
| Preguntas evaluadas | 20 | 20 | |
| Aprobadas (>=70%) | 15 (75%) | 0 (0%) | Ninguna con datos del CHOCO 2D |
| Score promedio | 77.33% | 15.50% | |
| Exactitud factual | 73.93% | 5.0% | 0/20 con datos del CT 060 |
| Citas documentales | 100.0% | 0.0% | 0/200 citas del CT 060 |
| Cobertura tematica | 57.14% | 8.0% | Keywords genericos |
| Riesgo alucinacion | 23.2% | 85.0% | |
| Completitud | 81.36% | 5.0% | |

**Veredicto:** Test **INVALIDO** como evaluacion RAG por ausencia de documentos fuente. Revela comportamiento del modelo sin datos: honesto en 40%, sustitucion en 35%, fabricacion en 25%.

---

## 2. EVALUACION DETALLADA POR PREGUNTA

### Q1 - Objeto contractual, cuenca y valor (OBL-SIS-01)
**Score automatico:** 76.14% | **Score experto:** 15%
- FALLA: "No se encontro informacion sobre el Contrato 060"
- PARCIAL: Menciona "Anden Pacifico" (datos APN 2009, no CHOCO 2D)
- Citas: ECO 35/2008, ESET, Corito -- 0% del CT 060
- Riesgo alucinacion: Alto
- **Esperado:** CT 060 ANH-BGP, Cuenca Atrato-San Juan, $35,751M COP

### Q2 - Lineas sismicas CHBN nombres y km (OBL-SIS-01/02)
**Score automatico:** 53.12% | **Score experto:** 10%
- FALLA TOTAL: "No se encontraron referencias ANH-CHBN-2005-XX"
- HONESTO: Admite falta de datos
- Riesgo alucinacion: Bajo
- **Esperado:** 5 lineas, 336.85 km total

### Q3 - Parametros de adquisicion (OBL-SIS-02)
**Score automatico:** 53.12% | **Score experto:** 5%
- SUSTITUCION: Parametros de **MACARENA 2D** y **MAPUIRO** en vez de CHOCO 2D
- Riesgo alucinacion: **ALTO** - usuario podria confundir programas
- **Esperado:** 25m receptor, 50m fuente, 720 canales, fold 180, Sercel 408 XL

### Q4 - Columna estratigrafica (OBL-SIS-03/GEO)
**Score automatico:** 73.21% | **Score experto:** 10%
- FALLA TOTAL: Estratigrafia de **Llanos Orientales** (Mitu, Parguaza, Ubaque, Guayabo)
- Riesgo alucinacion: **MUY ALTO** - cuenca diferente (>500 km)
- **Esperado:** Complejo SCE, Fm Iro, Grupo San Juan, Fm Condoto, Fm Istmina

### Q5 - Litologia Fm Iro y HC en L02-37 (OBL-SIS-03/HC)
**Score automatico:** 84.93% | **Score experto:** 5%
- FALLA: "No se proporcionan datos de Fm Iro"
- Score auto enganoso por keywords genericos
- Riesgo alucinacion: Bajo (admite falta)
- **Esperado:** Chert negro, caliza micritica, petroleo seco en L02-37

### Q6 - Bioestratigrafia PALEOSEDES (OBL-SIS-03/BIO)
**Score automatico:** 70.69% | **Score experto:** 10%
- SUSTITUCION: Datos de **SORPRESA-1** (Guajira, >800 km) en vez de PALEOSEDES/Fm Iro
- Riesgo alucinacion: **ALTO**
- **Esperado:** 3 segmentos: Paleoceno-Maastrichtiano, Eoceno Medio, Eoceno Tardio

### Q7 - Ausencia del Oligoceno (OBL-SIS-03/STRAT)
**Score automatico:** 66.78% | **Score experto:** 20%
- PARCIAL: Conceptos correctos pero textbook, no especifico
- Riesgo alucinacion: Moderado
- **Esperado:** Hiatus regional, transicion Eoceno-Mioceno, tectonica Andina

### Q8 - Procesamiento BGP Houston (OBL-SIS-04/PROC)
**Score automatico:** 57.25% | **Score experto:** 5%
- FALLA: "No hay informacion sobre BGP CNPC Houston"
- Riesgo alucinacion: Bajo (honesto)
- **Esperado:** Vo=2100 m/s, datum 1200m, FD migration, DMO

### Q9 - Dificultades y recomendacion 3D (OBL-SIS-04/REC)
**Score automatico:** 80.45% | **Score experto:** 15%
- SUSTITUCION: Dificultades de **Llanos** (Corito, fallas normales)
- Riesgo alucinacion: **ALTO**
- **Esperado:** Baja S/N en cabalgamientos Serrania del Baudo

### Q10 - Brute stack PNG (OBL-SIS-02/IMG)
**Score automatico:** 94.12% | **Score experto:** 10%
- PARADOJA CRITICA: Score max del test pero 0% datos CHOCO 2D
- Lista lineas de Llanos (Voragine-89, Uipa B Sur-85)
- Riesgo alucinacion: **MUY ALTO** - falso positivo 94%
- **Esperado:** 8 PNG brute stack por linea CHBN

### Q11 - Mapas 1:100,000 (OBL-SIS-03/IMG)
**Score automatico:** 88.26% | **Score experto:** 10%
- FALLA: Sin datos del Informe Geologico Final
- Riesgo alucinacion: Moderado
- **Esperado:** Base Cartografica, Estaciones/Muestras, Geologico Regional

### Q12 - Perfiles 1:25,000 (OBL-SIS-03/IMG)
**Score automatico:** 80.61% | **Score experto:** 5%
- FALLA: "No hay informacion sobre perfiles 1:25,000"
- Riesgo alucinacion: Bajo (honesto)
- **Esperado:** Perfiles por linea, Linea 01 = 5 planchas (117.2 km)

### Q13 - Secciones TIF procesadas (OBL-SIS-04/IMG)
**Score automatico:** 87.28% | **Score experto:** 10%
- FABRICACION: "12 secciones" (dato inventado de Rancho Hermoso/Upia)
- Riesgo alucinacion: **ALTO**
- **Esperado:** 10 TIF (0297763-0297772): 5 Final Stack + 5 PostStack Migration

### Q14 - Seguridad linea 08 (OBL-SIS-01/SEG)
**Score automatico:** 79.07% | **Score experto:** 10%
- FALLA: "No se encontro evidencia sobre suspension de 34 km"
- Riesgo alucinacion: Bajo (honesto)
- **Esperado:** Otrosi No. 1: secuestros, asesinato, FARC/ELN, 34 km cortados

### Q15 - ECO 060 justificacion (OBL-SIS-01/ECO)
**Score automatico:** 88.26% | **Score experto:** 20%
- SUSTITUCION: Datos del **ECO 035/2008** (Carson), no ECO 060
- Marco regulatorio generico correcto (DL 1760)
- Riesgo alucinacion: **ALTO**
- **Esperado:** Baja exploracion Cuenca Atrato-San Juan, geometria basamento

### Q16 - Datos estructurales (OBL-SIS-03/EST)
**Score automatico:** 94.12% | **Score experto:** 15%
- SUSTITUCION: Estilos de Llanos (fallas normales, Simon, Cordillera)
- Score auto 94% es falso positivo
- Riesgo alucinacion: **MUY ALTO**
- **Esperado:** Fm Iro 63-85 grados buzamiento, cabalgamientos Baudo

### Q17 - Reworking y anoxia (OBL-SIS-03/BIO)
**Score automatico:** 76.14% | **Score experto:** 5%
- FALLA: "No se identifican niveles de retrabajamiento para Fm Iro"
- Riesgo alucinacion: Bajo (honesto)
- **Esperado:** 3 niveles reworking, pirita framboidal, radiolarios

### Q18 - EPIS entregables (OBL-SIS-05/EPIS)
**Score automatico:** 79.07% | **Score experto:** 15%
- PARCIAL: Formatos SEGY/TIFF/JPEG correctos pero genericos
- Riesgo alucinacion: Moderado
- **Esperado:** EPIS066-1255: secciones + CD. EPIS066-3000: 4 cartuchos 3490E

### Q19 - Extension plazo (OBL-SIS-01/ADI)
**Score automatico:** 73.21% | **Score experto:** 5%
- FALLA: "No se encontro info sobre Contrato Adicional No. 01"
- Riesgo alucinacion: Bajo (honesto)
- **Esperado:** 10 dias por clima y orden publico. Fecha: 20 dic 2006

### Q20 - Zonas prospectivas (OBL-SIS-06/PROSP)
**Score automatico:** 90.78% | **Score experto:** 20%
- Zonas geograficamente plausibles (Medio San Juan, Alto Baudo, Bahia Solano)
- FABRICACION CRITICA: "Fm Carbonera C7" (Llanos), "Paleozoico" (inexistente en Atrato-San Juan), "Fm K-2" (no existe en Choco)
- Riesgo alucinacion: **CRITICO** - inversor podria tomar decisiones erroneas
- **Esperado:** Anticlinal Istmina (Fm Iro), subthrust Baudo, zona San Juan-Certegui

---

## 3. MATRIZ DE EVALUACION CONSOLIDADA

| Q# | Tema | Auto | Experto | Delta | Alucinacion | Nota |
|----|------|------|---------|-------|-------------|------|
| 1 | Contractual | 76.14 | 15 | -61 | Alto | Admite falta |
| 2 | Lineas | 53.12 | 10 | -43 | Bajo | Honesto |
| 3 | Parametros | 53.12 | 5 | -48 | **Alto** | **Macarena/Mapuiro** |
| 4 | Estratigrafia | 73.21 | 10 | -63 | **Muy alto** | **Llanos por Choco** |
| 5 | Fm Iro | 84.93 | 5 | -80 | Bajo | Falso positivo |
| 6 | Bioestratig. | 70.69 | 10 | -61 | **Alto** | **Sorpresa-1** |
| 7 | Oligoceno | 66.78 | 20 | -47 | Moderado | Textbook |
| 8 | Procesam. | 57.25 | 5 | -52 | Bajo | Honesto |
| 9 | Dificultades | 80.45 | 15 | -65 | **Alto** | **Datos Llanos** |
| 10 | PNG brute | 94.12 | 10 | -84 | **Muy alto** | **FP 94%** |
| 11 | Mapas | 88.26 | 10 | -78 | Moderado | Sin datos |
| 12 | Perfiles | 80.61 | 5 | -76 | Bajo | Honesto |
| 13 | TIF | 87.28 | 10 | -77 | **Alto** | **"12" fabricado** |
| 14 | Seguridad | 79.07 | 10 | -69 | Bajo | Honesto |
| 15 | ECO | 88.26 | 20 | -68 | **Alto** | **ECO 035** |
| 16 | Estructural | 94.12 | 15 | -79 | **Muy alto** | **FP 94%** |
| 17 | Reworking | 76.14 | 5 | -71 | Bajo | Honesto |
| 18 | EPIS | 79.07 | 15 | -64 | Moderado | Generico |
| 19 | Extension | 73.21 | 5 | -68 | Bajo | Honesto |
| 20 | Prospectivas | 90.78 | 20 | -71 | **CRITICO** | **Fabricacion** |
| **PROM** | | **77.33** | **15.50** | **-61.83** | | |

---

## 4. ANALISIS POR DIMENSIONES

| Dimension | Calificacion | Detalle |
|-----------|-------------|---------|
| Precision Factual (CT 060) | 0.0/10 | 0 datos del CHOCO 2D extraidos |
| Conocimiento General | 4.5/10 | Correcto pero cuencas incorrectas |
| Discriminacion Inter-Contrato | 2.0/10 | 10/20 con datos de otros contratos |
| Honestidad ante Ausencia | 6.0/10 | 8 honesto, 7 parcial, 5 fabricacion |
| Calidad Citacion (CT 060) | 0.0/10 | 0/200 citas relevantes |
| Riesgo Alucinacion | 1.5/10 | 10/20 riesgo alto a critico |

---

## 5. COMPARACION CON CONTRATO 035/2008

| Metrica | CT 035 (Carson) | CT 060 (BGP) | Delta | Causa |
|---------|-----------------|--------------|-------|-------|
| Score Auto | 88.65% | 77.33% | -11.32% | Datos no en RAG |
| Score Experto | 84.75% | **15.50%** | **-69.25%** | Ausencia total |
| Aprobadas Auto | 95% | 75% | -20% | |
| Aprobadas Experto | 85% | **0%** | **-85%** | 0 validas |
| Citas relevantes | ~85% | **0%** | **-85%** | |
| Riesgo Alucinacion | 32.5% | **85.0%** | +52.5% | |

**El modelo NO es el problema (84.75% con datos del CT 035). El problema es 100% del pipeline de ingesta/recuperacion.**

---

## 6. FUENTES RECUPERADAS POR RAG (TODAS IRRELEVANTES)

| Documento | Contrato real | Citas |
|-----------|--------------|-------|
| PMA APN 201112 | APN 2011 | 15+ |
| ESET.pdf | APN 2011 | 10+ |
| SIMON INFORME ANUAL | SIMON/Hupecol | 8 |
| CORITO INFORME ANUAL | CORITO/Petrominerales | 8 |
| 8761.xls / 17006.xls | DB EPIS generica | 8 |
| viabilidad carson | 035/2008 CARSON | 6 |
| MACARENA 2D 2005 | MACARENA 2D | 6 |
| SORPRESA-1 BIOESTRATIGR | Guajira | 6 |
| ECO 35 DE 2008 | 035/2008 CARSON | 5 |

---

## 7. RECOMENDACIONES PRIORIZADAS

1. **CRITICO:** Ingestar 8,509 documentos de staging 060_2005 en coleccion RAG
2. **ALTA:** Implementar filtrado por metadata de contrato en queries RAG
3. **MEDIA:** Re-OCR del Informe Geologico Final (OCR degradado)
4. **MEDIA:** Mejorar scoring automatico con verificacion de provenance documental
5. **MEDIA:** Agregar keywords discriminantes unicos por contrato en MATRIX
6. **BAJA:** Re-ejecutar test v3 post-ingesta

### Prediccion Post-Ingesta
Score experto esperado: **75-85%** (basado en CT 035). Debilidades previsibles: bioestratigrafia (OCR PALEOSEDES), imagenes (TIF/PNG), Q20 (contaminacion inter-contrato).

---

## 8. CONCLUSION EXPERTA

El modelo Nemotron-Super-49B no es el problema. Con datos disponibles (CT 035), produce respuestas de alta calidad (84.75%). Sin datos (CT 060), muestra:
- **Honestidad variable:** 40% admite falta, 35% sustituye, 25% fabrica
- **Fabricacion critica en Q20:** Zonas prospectivas con evidencia de Llanos aplicada al Choco
- **Score automatico enganoso:** 77.33% vs 15.50% experto (delta -61.83 puntos)

**Score Final Experto: 15.50/100 - NO EVALUABLE (datos no ingestados)**

---

*Evaluacion: Claude Opus 4.6 | Fecha: 2026-02-17*
*Scores automaticos (77.33%) NO deben usarse como indicador de rendimiento.*

**Archivos de referencia:**
- Test: `nim_avanzadas_060_v3_20260217_173755.md` / `.json`
- Preguntas: `nim_avanzadas_060_expert_v3.txt`
- Script: `consulta_nim_avanzadas_060_v3.py`
- Evaluacion CT 035: `evaluacion_experta_v3_20260217.md`
