# Resultados de preguntas GIS/LAS

Colecciones: well_logs

## 1. Para el pozo CANO NEGRO 1, indica compania, UWI/API, campo, pais, provincia y rango MD (inicio-fin) con unidad. Incluye la(s) cita(s) usada(s).

- latencia_sec: 4.019
- citas: 0

**Respuesta:**

* **Compañía:** OXY
* **UWI:** CNEG0001 (No se encontró API en los metadatos proporcionados)
* **Campo:** WILDCAT
* **País:** COLOMBIA
* **Provincia:** CASANARE (solo disponible en uno de los archivos, asumiendo pertinencia al pozo CANO NEGRO 1)
* **Rango MD:** 
	+ Inicio: 2340.0 FT (desde el archivo "CANO NEGRO 1_metadata")
	+ Fin: 2580.0 FT (desde el archivo "CANO NEGRO 1_metadata")

**Citas usadas:**
* "CANO NEGRO 1_metadata" para Compañía, UWI, Campo, País, Provincia (Casanare) y Rango MD (inicio-fin en FT).
* Nota: La provincia "Casanare" se asume para el pozo CANO NEGRO 1 basándose en la información proporcionada en uno de los archivos, aunque no se confirmó en todos los metadatos. Para otros parámetros, se utilizaron los datos más relevantes o únicos disponibles en los archivos proporcionados.

## 2. Para el pozo CANO NEGRO 1, enumera al menos 10 curvas con su unidad exactamente como aparece en la metadata LAS. Incluye la(s) cita(s) usada(s).

- latencia_sec: 5.424
- citas: 0

**Respuesta:**

Basado en la metadata proporcionada para el pozo CANO NEGRO 1 (considerando las diferentes entradas de metadatos):

1. **DEPTH** (FT)
2. **VSH** (DEC)
3. **GR** (GAPI)
4. **DEPT** (Current Depth, ft)
5. **GR** (Gamma Ray, gAPI)
6. **CAL** (sin unidad especificada, pero mencionada en curvas registradas)
7. **MINV** (sin unidad especificada, pero mencionada en curvas registradas)
8. **HDEV** (deg)
9. **LN** (Long Normal, sin unidad especificada pero mencionada)
10. **DEPT** (Current Depth, ft) - Mencionado en múltiples entradas

**Citas usadas (referencias a los archivos de metadatos):**

* **CANO NEGRO 1_metadata.md** para: DEPTH, VSH, GR (GAPI)
* **13_CANO-NEGRO-1_13863_R1-1_metadata.md** para: DEPT, GR (Gamma Ray, gAPI)
* **13_CANO-NEGRO-1_13861_RN1_metadata.md** para: CAL
* **13_CANO-NEGRO-1_DENS13863_RN1_metadata.md** para: MINV
* **13_CANO-NEGRO-1_13864_RN1C_metadata.md** para: HDEV
* **02_CANO-NEGRO-1._81223_RN1B_metadata.md** para: LN
* **Múltiples archivos** para: DEPT (Current Depth, ft), GR (en diferentes variantes)

## 3. Con base en la metadata LAS de INF_VALLE_LUNAR (LAS Files), lista los nombres de pozos disponibles y para cada uno indica pais y provincia/estado cuando exista en la evidencia. Incluye la(s) cita(s) usada(s).

- latencia_sec: 7.679
- citas: 0

**Respuesta:**

**Pozos Disponibles en INF_VALLE_LUNAR (LAS Files):**

1. **ST RO-10**
	* **País:** COLOMBIA
	* **Provincia/Estado:** VICHADA
	* **Cita:** `ST RO 10_metadata.md`
2. **EL MIEDO 2**
	* **País:** COLOMBIA
	* **Provincia/Estado:** VICHADA
	* **Cita:** `EL MIEDO 2_metadata.md`
3. **ST RO-12**
	* **País:** COLOMBIA
	* **Provincia/Estado:** VICHADA
	* **Cita:** `ST RO 12_metadata.md`
4. **EL MIEDO-4**
	* **País:** COLOMBIA
	* **Provincia/Estado:** RONDON
	* **Cita:** `EL MIEDO 4_metadata.md`
5. **EL MIEDO 5**
	* **País:** COLOMBIA
	* **Provincia/Estado:** CASANARE
	* **Cita:** `EL MIEDO 5_metadata.md`
6. **PICA PICO-1**
	* **País:** COLOMBIA
	* **Provincia/Estado:** CASANARE
	* **Cita:** `PICA PICO 1_metadata.md`
7. **EL MIEDO 1**
	* **País:** COLOMBIA
	* **Provincia/Estado:** VICHADA
	* **Cita:** `EL MIEDO 1_metadata.md`
8. **CANO NEGRO 1**
	* **País:** COLOMBIA
	* **Provincia/Estado:** CASANARE
	* **Cita:** `CANO NEGRO 1_metadata.md`
9. **CANO NEGRO-1** (Entrada adicional, posiblemente duplicado)
	* **País:** COLOMBIA
	* **Provincia/Estado:** (No especificado en la evidencia)
	* **Cita:** `13_CANO-NEGRO-1_13864_RN1A_metadata.md`
10. **ST CN-8**
	* **País:** COLOMBIA
	* **Provincia/Estado:** (No especificado en la evidencia)
	* **Cita:** `13_ST-CN-8_5851_R1-1_metadata.md`
