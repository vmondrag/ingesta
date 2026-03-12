# Informe Consolidado de Ingestas - Feb 14 a Feb 18, 2026

**Periodo:** 2026-02-14 a 2026-02-18
**Sistema:** NIM RAG (Milvus + NIM LLM + Ingestor)
**Fuente de datos:** `/mnt/FDATA/F-DATA-PDF/` (18 directorios)

---

## 1. Linea de Tiempo General

```
2026-02-14 22:08 UTC  ┃ Intento 1: ingesta_total (abortado, log incompleto)
2026-02-14 22:09 UTC  ┃ Intento 2: ingesta_total (verificacion servicios OK, abortado)
                      ┃
2026-02-14 22:14 UTC  ┃ INGESTA TOTAL (exitosa)
        │             ┃   Script: nohup_ingesta_total.sh
        │             ┃   Config: VARIANT=compact, CHUNK_SIZE=512, CHUNK_OVERLAP=80
        │             ┃   Servicios verificados: RAG, reranking, ingestor, minio, NIM-LLM,
        │             ┃     embeddings, milvus (todos OK)
        │  22:14      ┃   Paso 1: Generar staging (compact)
        │  22:16      ┃   Paso 2: Ingesta 3 colecciones
        │             ┃     gis_metadata:  25 OK / 0 fail
        │             ┃     well_logs:    328 OK / 281 fail
        │             ┃     docs_content: 6,542 OK / 782 fail
        ▼             ┃
2026-02-15 07:01 UTC  ┃ INGESTA TOTAL COMPLETADA (8.8 horas)
                      ┃   Total: 6,895 exitosos / 1,063 fallidos
                      ┃
2026-02-14 22:36      ┃ Manifests generados:
                      ┃   well_logs_manifest.csv (609 rows)
                      ┃   docs_content_manifest.csv (7,324 rows)
                      ┃   gis_metadata_manifest.csv (25 rows)
                      ┃
2026-02-14 22:41      ┃ Validacion LAS: preguntas sobre GR, MD de pozos EL MIEDO
2026-02-14 22:53-23:16┃ Validacion GIS/LAS: 10 preguntas sobre Bloques.shp, pozos
                      ┃
                      ┃ ─────────────────────────────────────────────────────────
                      ┃
2026-02-16 21:25 UTC  ┃ VALIDACION NIM - Contrato 035_2008 (smoketest)
2026-02-16 21:50      ┃   nim_avanzadas_035: 20 preguntas (v1)
2026-02-16 22:05      ┃   nim_avanzadas_035: 20 preguntas (v1 rerun)
2026-02-16 22:13      ┃   nim_avanzadas_035: 20 preguntas (v1 rerun 2)
2026-02-16 22:20      ┃   nim_avanzadas_035: 20 preguntas full
                      ┃
                      ┃ ─────────────────────────────────────────────────────────
                      ┃
2026-02-17 00:18 UTC  ┃ PILOTO - dry-run #1 (DRY_RUN=1, SKIP_INGEST=1)
                      ┃   25 contratos clasificados, 22 existentes
                      ┃   8 contratos tier-1 seleccionados para piloto
                      ┃
2026-02-17 00:21 UTC  ┃ PILOTO - dry-run #2 (sin sufijo coleccion)
                      ┃   035_2008: 7,324 docs fail (coleccion sin sufijo, conflicto)
                      ┃
2026-02-17 00:26 UTC  ┃ PILOTO - dry-run #3 (con sufijo coleccion, solo GIS)
                      ┃   035_2008 gis: 25 OK
                      ┃
2026-02-17 00:31 UTC  ┃ PILOTO REAL (DRY_RUN=0, SKIP_INGEST=0)
        │             ┃   COLLECTION_SUFFIX=_pilot_20260217_003101
        │             ┃   ENABLE_CUSTOM_METADATA=1
        │             ┃   8 contratos, 3 colecciones por contrato
        │             ┃
        │  00:31      ┃   1. 035_2008 (onshore_geophysics) - CARSON
        │             ┃      gis:  25 OK / 0 fail
        │             ┃      well_logs: 348 OK / 261 fail
        │             ┃      docs_content: 6,562 OK / 762 fail
        │             ┃      Duracion: ~8.9 horas
        │             ┃
        │  09:26      ┃   2. 060_2005 (seismic_acquisition) - BGPCOL
        │             ┃      gis: 0 / well_logs: 0
        │             ┃      docs_content: 3,263 OK / 5,246 fail
        │             ┃      Duracion: ~10.1 horas
        │             ┃
        │  19:31      ┃   3. 440_2020 (geological_mapping) - UPTC
        │             ┃      gis: 0 / well_logs: 0
        │             ┃      docs_content: 1,870 OK / 974 fail
        │             ┃      Duracion: ~4.8 horas
        │             ┃
2026-02-18            ┃
        │  00:20      ┃   4. 535_2018 (seismic_acquisition) - SANDER
        │             ┃      gis: 0 / well_logs: 0
        │             ┃      docs_content: 50 OK / 3 fail
        │             ┃      Duracion: ~7 min
        │             ┃
        │  00:27      ┃   5. 214_2015 (geological_mapping) - LITHOSPERA
        │             ┃      gis: 0 / well_logs: 0
        │             ┃      docs_content: 264 OK / 956 fail
        │             ┃      Duracion: ~1.5 horas
        │             ┃
        │  01:59      ┃   6. 481_2020 (generic) - SGC
        │             ┃      gis: 0 / well_logs: 0
        │             ┃      docs_content: 151 OK / 38 fail
        │             ┃      Duracion: ~24 min
        │             ┃
        │  02:23      ┃   7. 086_2007 (geological_mapping) - UNAL
        │             ┃      gis: 0 / well_logs: 0 / docs: 0
        │             ┃      well_logs: 1,884 OK / 3 fail
        │             ┃      Duracion: ~1.8 horas
        │             ┃
        │  04:11      ┃   8. CBM (well_drilling)
        │             ┃      gis: 0 / well_logs: 0 / docs: 0
        │             ┃      (directorio vacio - sin contenido procesable)
        ▼             ┃
2026-02-18 04:11 UTC  ┃ PILOTO COMPLETADO (27.7 horas)
                      ┃
        │  01:08      ┃ VALIDACION NIM - Contratos 440, 535, 060
        │  01:09      ┃   nim_avanzadas_440_v3: 23 preguntas
        │             ┃   nim_avanzadas_535_v3: 23 preguntas
        │             ┃   nim_avanzadas_060_v3: 25 preguntas
        ▼             ┃
                      ┃
2026-02-17 14:52      ┃ VALIDACION NIM - Contrato 035 (v2)
2026-02-17 15:17      ┃ VALIDACION NIM - Contrato 035 (v3, 25 preguntas)
2026-02-17 17:35      ┃ VALIDACION NIM - Contrato 060 (v3, 25 preguntas)
```

---

## 2. Ingesta Total - Feb 14 (Base del Sistema)

La primera ingesta cargo los manifests globales de los 18 directorios de `LISTA_INGESTA_DIRECTORIOS.md` a 3 colecciones base en Milvus.

### 2.1 Configuracion

| Parametro | Valor |
|-----------|-------|
| **Script** | `nohup_ingesta_total.sh` → `run_ingesta_contenido_total.sh` |
| **Ingestor** | `http://localhost:8082/v1` |
| **Variant** | `compact` |
| **Chunk size** | 512 |
| **Chunk overlap** | 80 |
| **Log** | `ingesta_total_20260214_221440.log` |

### 2.2 Servicios verificados

| Servicio | Endpoint | Estado |
|----------|----------|--------|
| RAG health | localhost:8081 | OK |
| Reranking | localhost:1976 | OK |
| Ingestor | localhost:8082 | OK |
| MinIO | localhost:9010 | OK |
| NIM-LLM | localhost:8999 | OK |
| Embeddings | localhost:9080 | OK |
| Milvus | localhost:9091 | OK |

### 2.3 Resultados por coleccion

| Coleccion | Manifest rows | Exitosos | Fallidos | % exito |
|-----------|---------------|----------|----------|---------|
| `gis_metadata` | 25 | 25 | 0 | 100% |
| `well_logs` | 609 | 328 | 281 | 53.9% |
| `docs_content` | 7,324 | 6,542 | 782 | 89.3% |
| **TOTAL** | **7,958** | **6,895** | **1,063** | **86.6%** |

**Inicio:** 2026-02-14 22:14 UTC
**Fin:** 2026-02-15 07:01 UTC
**Duracion:** 8.8 horas

### 2.4 Datos GIS ingestados

25 registros GIS incluyendo:
- Bloques de contratos (Bloques.shp)
- Mapas de anomalia Bouguer (BOUGLANDCORDILLERA, BOUGANHLLANOS267, etc.)
- Anomalia Free Air, Gravimetria, Magnetometria
- Puntos de control residual (POINTCONTRORESID)

### 2.5 Datos Well Logs ingestados

328 registros de pozos (de 609 en manifest). Los 281 fallidos corresponden principalmente a formatos no soportados o archivos corruptos.

### 2.6 Contenido documental ingestado

6,542 documentos de contenido (de 7,324 en manifest). Los 782 fallidos incluyen archivos de imagen (TIF, JPG) que el ingestor no pudo procesar como texto.

### 2.7 Manifests globales generados

| Archivo | Filas | Ubicacion |
|---------|-------|-----------|
| `docs_content_manifest.csv` | 7,324 | `/home/user/ingesta/manifests/` |
| `well_logs_manifest.csv` | 609 | `/home/user/ingesta/manifests/` |
| `gis_metadata_manifest.csv` | 25 | `/home/user/ingesta/manifests/` |

---

## 3. Validaciones GIS/LAS - Feb 14

Inmediatamente despues de la ingesta total, se ejecutaron preguntas de validacion para verificar la calidad de los datos ingestados.

### 3.1 Preguntas GIS/LAS (10 preguntas)

**Archivo:** `/home/user/ingesta/questions/gis_las_10.txt`

Preguntas sobre:
- Sistema de referencia espacial (CRS) de Bloques.shp
- Conteo de entidades y tipo geometrico
- Campos de atributos principales
- Extent reportado (xmin, ymin, xmax, ymax)
- Metadata de pozos (compania, campo, UWI/API)

### 3.2 Validacion LAS (3 preguntas)

**Archivo:** `/home/user/ingesta/questions/las_citas_3.txt`

Preguntas especificas sobre:
- Registros GR (Gamma Ray) de pozos EL MIEDO-2 y EL MIEDO-4
- MD Inicio/MD Fin por pozo
- Calculo de solape vertical entre pozos
- Relacion tecnica entre curvas GR

---

## 4. Piloto Multi-Contrato - Feb 17-18

### 4.1 Objetivo

Ingestar 8 contratos seleccionados (tier-1 y tier-2) con colecciones separadas (sufijo `_pilot_*`) para evaluar la calidad por contrato individual.

### 4.2 Configuracion

| Parametro | Valor |
|-----------|-------|
| **Script** | `run_piloto.sh` |
| **Contratos** | 8 (de `/home/user/ingesta/config/pilot_contracts.txt`) |
| **COLLECTION_SUFFIX** | `_pilot_20260217_003101` |
| **ENABLE_CUSTOM_METADATA** | `1` |
| **Colecciones por contrato** | 3 (gis_metadata, well_logs, docs_content) |
| **Log** | `piloto_real_20260217_003101.log` |

### 4.3 Lista de contratos piloto

**Archivo:** `/home/user/ingesta/config/pilot_contracts.txt`

```
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_060_2005_CT_ANH_BGPCOL
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_440_2020_CTI_ANH_UPTC
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_535_2018_CT_ANH_SANDER
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_214_2015_CT_ANH_LITHOSPERA
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_481_2020_CVID_ANH_SGC_428_2020_CVM_ANH_SGC
/mnt/FDATA/F-DATA-PDF/ORGANIZADO_086_2007_CTI_ANH_UNAL
/mnt/FDATA/F-DATA-PDF/CBM
```

### 4.4 Clasificacion de contratos (25 detectados, 8 piloto)

| Contrato | Dominio | Tier | Docs | En piloto |
|----------|---------|------|------|-----------|
| 535_2018 | seismic_acquisition | 1 | 53 | Si |
| 440_2020 | geological_mapping | 1 | 2,844 | Si |
| 463_2021 | geological_mapping | 1 | 787 | No |
| 481_2020 | generic | 1 | 189 | Si |
| 035_2008 | onshore_geophysics | 1 | 7,324 | Si |
| 060_2005 | seismic_acquisition | 1 | 8,509 | Si |
| MULTICLIENTE | seismic_acquisition | 1 | 51 | No |
| 214_2015 | geological_mapping | 1 | 1,220 | Si |
| 086_2007 | geological_mapping | 2 | 0 (well_logs) | Si |
| CBM | well_drilling | 2 | 0 | Si |
| BASE_DATOS_ASSET | generic | 2 | 0 | No |
| 314_2015 | generic | 2 | 0 | No |
| 074_2005 | onshore_geophysics | 2 | 0 | No |
| 169_2012 | geological_mapping | 2 | 0 | No |
| 014_2010 | generic | 2 | 0 | No |
| 2072122_2007 | seismic_acquisition | 2 | 0 | No |
| 431_2020 | geological_mapping | 2 | 0 | No |
| 097_2005 | geological_mapping | 2 | 0 | No |
| 2101705_2010 | generic | 2 | 0 | No |
| 058_2013 | generic | 2 | 0 | No |
| 203_2012 | geological_mapping | 2 | 0 | No |
| 236_2021 | generic | 2 | 0 | No |

**Nota:** Los contratos tier-2 con 0 docs tienen metadata en `/mnt/FDATA/F-DATA/` pero no en `/mnt/FDATA/F-DATA-PDF/`.

### 4.5 Resultados del piloto por contrato

| # | Contrato | Dominio | Inicio | Duracion | gis OK | well_logs OK/fail | docs OK/fail |
|---|----------|---------|--------|----------|--------|-------------------|-------------|
| 1 | **035_2008** | onshore_geophysics | 00:31 | ~8.9h | 25/0 | 348/261 | 6,562/762 |
| 2 | **060_2005** | seismic_acquisition | 09:26 | ~10.1h | 0 | 0 | 3,263/5,246 |
| 3 | **440_2020** | geological_mapping | 19:31 | ~4.8h | 0 | 0 | 1,870/974 |
| 4 | **535_2018** | seismic_acquisition | 00:20 (+1d) | ~7min | 0 | 0 | 50/3 |
| 5 | **214_2015** | geological_mapping | 00:27 (+1d) | ~1.5h | 0 | 0 | 264/956 |
| 6 | **481_2020** | generic | 01:59 (+1d) | ~24min | 0 | 0 | 151/38 |
| 7 | **086_2007** | geological_mapping | 02:23 (+1d) | ~1.8h | 0 | 1,884/3 | 0 |
| 8 | **CBM** | well_drilling | 04:11 (+1d) | ~1min | 0 | 0 | 0 |

### 4.6 Totales del piloto

| Coleccion | Exitosos | Fallidos | Total |
|-----------|----------|----------|-------|
| `gis_metadata_pilot_*` | 25 | 0 | 25 |
| `well_logs_pilot_*` | 2,232 | 264 | 2,496 |
| `docs_content_pilot_*` | 12,160 | 7,979 | 20,139 |
| **TOTAL** | **14,417** | **8,243** | **22,660** |

**Inicio:** 2026-02-17 00:31 UTC
**Fin:** 2026-02-18 04:11 UTC
**Duracion total:** 27.7 horas

### 4.7 Manifests por contrato

| Contrato | docs_content | well_logs | gis_metadata | Ubicacion |
|----------|-------------|-----------|-------------|-----------|
| 035_2008 | 3.6 MB | 314 KB | 9.6 KB | `manifests/035_2008/` |
| 060_2005 | 4.7 MB | - | - | `manifests/060_2005/` |
| 440_2020 | 1.6 MB | - | - | `manifests/440_2020/` |
| 535_2018 | 21 KB | - | - | `manifests/535_2018/` |
| 214_2015 | 601 KB | - | - | `manifests/214_2015/` |
| 481_2020 | 85 KB | - | - | `manifests/481_2020/` |
| 086_2007 | - | 831 KB | - | `manifests/086_2007/` |
| CBM | - | - | - | `manifests/CBM/` |

### 4.8 Intentos previos al piloto real

| # | Fecha | DRY_RUN | SKIP_INGEST | Resultado |
|---|-------|---------|-------------|-----------|
| 1 | Feb 17 00:18 | 1 | 1 | Clasificacion OK, ingesta omitida (dry-run) |
| 2 | Feb 17 00:21 | 0 | 0 | 035_2008 fallo: 7,324 docs fail (sin sufijo coleccion, conflicto) |
| 3 | Feb 17 00:26 | 0 | 0 | 035_2008 gis OK, parcial (con sufijo coleccion) |
| 4 | Feb 17 00:31 | 0 | 0 | **Ejecucion exitosa completa** |

---

## 5. Validaciones NIM - Feb 16-18

Se ejecutaron preguntas expertas de validacion contra el sistema NIM RAG para evaluar la calidad de las respuestas con los datos ingestados.

### 5.1 Cronologia de validaciones

| Fecha/Hora | Contrato | Version | Preguntas | Archivo log |
|------------|----------|---------|-----------|-------------|
| Feb 16 21:25 | 035_2008 | smoketest | 3 | `nim_avanzadas_035_smoketest.json` |
| Feb 16 21:50 | 035_2008 | v1 | 20 | `nim_avanzadas_035_20260216_215001.json` |
| Feb 16 22:05 | 035_2008 | v1 (rerun) | 20 | `nim_avanzadas_035_20260216_220504.json` |
| Feb 16 22:13 | 035_2008 | v1 (rerun 2) | 20 | `nim_avanzadas_035_20260216_221305.json` |
| Feb 16 22:20 | 035_2008 | full20 | 20 | `nim_avanzadas_035_full20.json` |
| Feb 17 14:52 | 035_2008 | v2 | 25 | `nim_avanzadas_035_v2_20260217_145213.json` |
| Feb 17 15:17 | 035_2008 | **v3** | 25 | `nim_avanzadas_035_v3_20260217_151723.json` |
| Feb 17 17:35 | 060_2005 | **v3** | 25 | `nim_avanzadas_060_v3_20260217_173546.json` |
| Feb 17 17:37 | 060_2005 | v3 (rerun) | 25 | `nim_avanzadas_060_v3_20260217_173755.json` |
| Feb 18 01:08 | 440_2020 | **v3** | 23 | `nim_avanzadas_440_v3_20260218_010836.json` |
| Feb 18 01:08 | 535_2018 | **v3** | 23 | `nim_avanzadas_535_v3_20260218_010844.json` |
| Feb 18 01:09 | 060_2005 | v3 (rerun 2) | 25 | `nim_avanzadas_060_v3_20260218_010905.json` |

### 5.2 Archivos de preguntas

| Contrato | Archivo | Preguntas | Temas |
|----------|---------|-----------|-------|
| 035_2008 | `questions/nim_avanzadas_035_expert_v3.txt` | 25 | Geofisica, Cordillera Oriental, Soapaga, OBL-IA-01 a 07 |
| 060_2005 | `questions/nim_avanzadas_060_expert_v3.txt` | 25 | Sismica, BGPCOL, adquisicion |
| 440_2020 | `questions/nim_avanzadas_440_expert_v3.txt` | 23 | Geologia, UPTC, mapeo geologico |
| 535_2018 | `questions/nim_avanzadas_535_expert_v3.txt` | 23 | Sismica, SANDER, reprocesamiento |

### 5.3 Scripts de validacion

| Script | Funcion |
|--------|---------|
| `consulta_nim_avanzadas_035.py` | Queries v1 para 035_2008 |
| `consulta_nim_avanzadas_035_v2.py` | Queries v2 con citas |
| `consulta_nim_avanzadas_035_v3.py` | Queries v3 con evaluacion detallada |
| `consulta_nim_avanzadas_060_v3.py` | Queries v3 para 060_2005 |
| `consulta_nim_avanzadas_440_v3.py` | Queries v3 para 440_2020 |
| `consulta_nim_avanzadas_535_v3.py` | Queries v3 para 535_2018 |
| `consulta_gis_las_nim.py` | Queries GIS/LAS |

---

## 6. Detalle por Contrato

### 6.1 Contrato 035_2008 - CT_ANH_CARSON (Onshore Geophysics)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_035_2008_CT_ANH_CARSON` |
| **Dominio** | Geofisica terrestre (Cordillera Oriental, Soapaga) |
| **Docs en manifest** | 7,324 |
| **GIS** | 25 registros (mapas Bouguer, gravimetria, magnetometria) |
| **Well logs** | 609 (348 OK en piloto) |
| **Docs ingestados (piloto)** | 6,562 OK / 762 fail |
| **Validacion** | 25 preguntas expertas (v3), multiples reruns |
| **Staging** | `staging/035_2008/` |

### 6.2 Contrato 060_2005 - CT_ANH_BGPCOL (Seismic Acquisition)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_060_2005_CT_ANH_BGPCOL` |
| **Dominio** | Adquisicion sismica |
| **Docs en manifest** | 8,509 |
| **Docs ingestados (piloto)** | 3,263 OK / 5,246 fail |
| **Tasa de fallo** | 61.6% (muchos archivos de imagen TIF/JPG no procesables) |
| **Validacion** | 25 preguntas expertas (v3), 3 runs |
| **Staging** | `staging/060_2005/` |

### 6.3 Contrato 440_2020 - CTI_ANH_UPTC (Geological Mapping)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_440_2020_CTI_ANH_UPTC` |
| **Dominio** | Cartografia geologica |
| **Docs en manifest** | 2,844 |
| **Docs ingestados (piloto)** | 1,870 OK / 974 fail |
| **Validacion** | 23 preguntas expertas (v3) |
| **Staging** | `staging/440_2020/` |

### 6.4 Contrato 535_2018 - CT_ANH_SANDER (Seismic Acquisition)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_535_2018_CT_ANH_SANDER` |
| **Dominio** | Adquisicion sismica |
| **Docs en manifest** | 53 |
| **Docs ingestados (piloto)** | 50 OK / 3 fail |
| **Validacion** | 23 preguntas expertas (v3) |
| **Staging** | `staging/535_2018/` |

### 6.5 Contrato 214_2015 - CT_ANH_LITHOSPERA (Geological Mapping)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_214_2015_CT_ANH_LITHOSPERA` |
| **Dominio** | Cartografia geologica |
| **Docs en manifest** | 1,220 |
| **Docs ingestados (piloto)** | 264 OK / 956 fail |
| **Tasa de fallo** | 78.4% |
| **Staging** | `staging/214_2015/` |

### 6.6 Contrato 481_2020 - CVID_ANH_SGC (Generic)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_481_2020_CVID_ANH_SGC_428_2020_CVM_ANH_SGC` |
| **Dominio** | Generico (SGC - Servicio Geologico) |
| **Docs en manifest** | 189 |
| **Docs ingestados (piloto)** | 151 OK / 38 fail |
| **Staging** | `staging/481_2020/` |

### 6.7 Contrato 086_2007 - CTI_ANH_UNAL (Geological Mapping)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/ORGANIZADO_086_2007_CTI_ANH_UNAL` |
| **Dominio** | Cartografia geologica (UNAL) |
| **Well logs en manifest** | 1,887 |
| **Well logs ingestados** | 1,884 OK / 3 fail |
| **Docs contenido** | 0 (solo well logs) |
| **Staging** | `staging/086_2007/` |

### 6.8 CBM (Well Drilling)

| Atributo | Valor |
|----------|-------|
| **Directorio** | `/mnt/FDATA/F-DATA-PDF/CBM` |
| **Dominio** | Perforacion de pozos (Coal Bed Methane) |
| **Docs** | 0 |
| **Resultado** | Sin contenido procesable |

---

## 7. Colecciones Milvus Generadas

| Coleccion | Origen | Registros |
|-----------|--------|-----------|
| `gis_metadata` | Ingesta total (Feb 14) | 25 |
| `well_logs` | Ingesta total (Feb 14) | 328 |
| `docs_content` | Ingesta total (Feb 14) | 6,542 |
| `gis_metadata_pilot_20260217_003101` | Piloto (Feb 17) | 25 |
| `well_logs_pilot_20260217_003101` | Piloto (Feb 17) | 2,232 |
| `docs_content_pilot_20260217_003101` | Piloto (Feb 17) | 12,160 |
| `docs_visual_interpretation` | VLLM Run 1 (Feb 20) | 323 |

---

## 8. Arquitectura de Scripts Utilizados

```
Ingesta total (Feb 14):
  nohup_ingesta_total.sh
    └── run_ingesta_contenido_total.sh
          ├── generate_staging.py       # Genera staging y manifests
          └── ingest_from_manifest.py   # Ingesta al NIM RAG

Piloto multi-contrato (Feb 17-18):
  run_piloto.sh
    ├── classify_contracts.py           # Clasifica contratos
    ├── generate_staging.py             # Genera staging por contrato
    └── ingest_from_manifest.py         # Ingesta por coleccion

Validaciones NIM (Feb 16-18):
  run_preguntas_nim_avanzadas_035.sh
  run_preguntas_nim_avanzadas_035_v2.sh
  run_preguntas_nim_avanzadas_060_v3.sh
  run_preguntas_gis_las.sh
    ├── consulta_nim_avanzadas_*.py     # Queries por contrato
    └── consulta_gis_las_nim.py         # Queries GIS/LAS
```

---

## 9. Observaciones

1. **Alta tasa de fallo en 060_2005** (61.6%): Este contrato contiene principalmente archivos de imagen sismica (TIF, JPG) que el ingestor de texto no puede procesar. Los archivos exitosos corresponden a informes y documentos de texto.

2. **Alta tasa de fallo en 214_2015** (78.4%): Similar al caso anterior, muchos archivos no procesables por el ingestor de texto.

3. **086_2007 solo tiene well logs**: Este contrato de la UNAL tiene 1,884 registros de pozos pero no tiene documentos de contenido en formato procesable.

4. **CBM vacio**: El directorio CBM no contiene datos procesables.

5. **Duplicacion de datos**: La ingesta total (Feb 14) y el piloto (Feb 17) ingestaron datos superpuestos (035_2008 aparece en ambas) pero en colecciones distintas (`docs_content` vs `docs_content_pilot_*`).

6. **Evolucion de validaciones**: Las preguntas pasaron de smoketest (3 preguntas simples) → v1 (20 preguntas) → v2 (25 con citas) → v3 (25 con evaluacion detallada), mejorando iterativamente la evaluacion de calidad.
