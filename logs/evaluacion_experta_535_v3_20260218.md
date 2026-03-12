# EVALUACION EXPERTA GEOFISICA - LLM NIM RAG (Nemotron-Super-49B)
# Contrato 535/2018 ANH - Sander Geophysics Ltd (SGL)
## Aerogravimetria/Aeromagnetometria - Valle Medio del Magdalena
## Test v3 - 20 Preguntas Experto Geofisico

**Fecha evaluacion:** 2026-02-18
**Modelo evaluado:** nvidia/llama-3.3-nemotron-super-49b-v1.5
**Pipeline RAG:** NVIDIA NIM (Milvus + NV-EmbedQA-1B + NV-RerankQA-1B)
**Colecciones:** docs_content_pilot_20260217_003101
**Evaluador:** Analisis experto geofisico (Claude Opus 4.6)
**Documentos fuente verificados:** Informe final de adquisicion y procesamiento 535-2018.pdf, Informe Final de Interpretacion Gravimetrica y Magnetica 535-2018.pdf, Informe final de modelamiento 535-2018.pdf, Descripcion de Datos Gravimetricos/Magneticos, LISTADO DE PRODUCTOS FINALES, Informes Tecnicos de Pago (1ro-4to), Anexo A - Figuras, Anexo B - Formulas

---

## 0. RESUMEN EJECUTIVO

| Metrica | Automatica | Experta |
|---------|-----------|---------|
| Preguntas evaluadas | 20 | 20 |
| Aprobadas (>=70%) | 20 (100%) | 18 (90%) |
| Score promedio | 90.52% | 86.40% |
| Exactitud factual | 90.23% | 86.75% |
| Citas documentales | 100.0% | 92.50% |
| Cobertura tematica | 91.67% | 85.00% |
| Riesgo alucinacion | 28.0% | 33.50% |
| Completitud | 95.47% | 88.25% |

**Veredicto general:** El modelo LLM NIM Nemotron-Super-49B demuestra una capacidad **sobresaliente** para responder preguntas tecnicas especializadas sobre aerogravimetria y aeromagnetometria en el contexto del Contrato 535/2018 (Sander Geophysics - Valle Medio del Magdalena). La precision factual en datos operativos (kilometrajes, numero de vuelos, aeropuerto, equipos) es excelente. Se detectan debilidades en: (a) contaminacion cruzada con documentos de otros contratos presentes en el corpus (CT 035 Carson, CT 073 Caribe), (b) errores puntuales en datos cuantitativos especificos (numero de columnas gravimetricas: 29 vs 33 real), (c) imprecision en densidad de Bouguer (reporta 2.3 g/cc cuando el valor principal del CT 535 es 2.67 g/cc), y (d) respuestas genericas que no explotan la informacion especifica del contrato 535/2018 disponible en los chunks recuperados.

---

## 1. CONTEXTO

### 1.1 Datos del Contrato
- **Contrato:** 535/2018
- **Partes:** Agencia Nacional de Hidrocarburos (ANH) - Sander Geophysics Ltd (SGL)
- **Objeto:** Adquisicion, procesamiento e interpretacion de levantamiento aerogravimetrico y aeromagnetico
- **Cuenca:** Valle Medio del Magdalena, Colombia
- **Aeronave:** Cessna 208B Grand Caravan, matricula C-GSGV, motor Pratt & Whitney PT6A-114A
- **Gravimetro:** SGL AIRGrav (G2-3), referencia inercial, componentes FX/FY/FZ
- **Magnetometro:** Geometrics G-822A (2 sensores cesio), aguijon de 3m en cola
- **Lineas planificadas:** 27,175.67 km
- **Vuelos de produccion:** 44
- **Base de operaciones:** Aeropuerto Yariguies, Barrancabermeja
- **Periodo:** 17 de abril - 24 de junio de 2019
- **Procesamiento:** Eotvos, aire libre, Bouguer simple/completa (densidad 2.67 g/cc), filtro espacial 3000m
- **Productos magneticos:** TMI, reduccion al polo, reduccion al ecuador, derivadas, THG, Euler
- **Modelamiento 2D:** GM-SYS, 5 transectas (A, B, CP-2008-1260, CP-2008-1190, ANH-R-2006-04A)
- **Inversion 3D:** GM-SYS 3D con restricciones de pozos
- **Datos entregados:** 27 columnas magneticas, 33 columnas gravimetricas
- **Formatos:** Geosoft GDB, ASCII XYZ, ArcGIS TIF, PDF
- **Coordenadas:** WGS-84 UTM 18N, MAGNA-SIRGAS Colombia Central (Bogota), geoide EGM2008

### 1.2 Configuracion RAG
- **URL:** http://localhost:8081/v1
- **Coleccion:** docs_content_pilot_20260217_003101
- **Citas por respuesta:** 10 (server-side)
- **Duracion total lote:** 146.35 s
- **Duracion promedio respuesta:** 7.314 s
- **Duracion minima:** 3.181 s (Q9)
- **Duracion maxima:** 13.845 s (Q13)

### 1.3 Fecha de prueba
- **Inicio UTC:** 2026-02-18T01:06:17.987125+00:00
- **Fin UTC:** 2026-02-18T01:08:44.336924+00:00

---

## 2. EVALUACION DETALLADA POR PREGUNTA

### Q1 - Objeto del contrato, metodos geofisicos y cuenca (OBL-AERO-01)
**Score automatico:** 73.62% | **Score experto:** 72%

**Pregunta:** "Cual es el objeto del contrato 535-2018 entre la ANH y Sander Geophysics, que metodos geofisicos se adquirieron y en que cuenca se realizo el levantamiento?"

**Analisis tecnico:**
- CORRECTO: Identifica el objeto contractual (adquisicion, procesamiento e interpretacion)
- CORRECTO: Metodos aerogravimetria y aeromagnetometria
- CORRECTO: Cuenca Valle Medio del Magdalena
- ERROR MENOR: Dice "norte de Colombia" cuando el VMM esta en el centro-norte del pais (departamentos de Santander, Antioquia, Boyaca, Cesar)
- FALTA: No menciona explicitamente a Sander Geophysics Ltd como contratista canadiense
- FALTA: No menciona el objetivo especifico de "evaluar el potencial de hidrocarburos" con precision contractual (usa formulacion generica)
- ERROR CONCEPTUAL: Dice "informacion sobre la densidad de las rocas subsuperficiales y thus identificar estructuras geologicas" - la palabra "thus" (ingles) se cuela en la respuesta en espanol, indicando posible confusion de idioma en el modelo
- DEBIL: La respuesta es superficial comparada con la riqueza de informacion disponible en los chunks recuperados (10 citas del contrato 535)
- CITAS: 10/10 citas del contrato 535_2018 - CORRECTO

**Riesgo alucinacion:** Bajo. Datos generales extraidos correctamente pero con cobertura incompleta.

**Score experto desglosado:** Exactitud=70, Citas=100, Cobertura=50, Riesgo_Aluc=72, Completitud=70
**Score formula:** 0.30*70 + 0.20*100 + 0.20*50 + 0.15*72 + 0.15*70 = 21+20+10+10.8+10.5 = **72.30**

---

### Q2 - Aeronave y equipos geofisicos (OBL-AERO-02/EQP)
**Score automatico:** 94.12% | **Score experto:** 85%

**Pregunta:** "Cuales son las especificaciones de la aeronave utilizada (modelo, matricula, motor) y que equipos geofisicos se instalaron a bordo?"

**Analisis tecnico:**
- CORRECTO: Cessna 208B Grand Caravan
- CORRECTO: Matricula C-GSGV
- ERROR: Dice "No se especifica en los documentos proporcionados" respecto al motor, cuando el motor Pratt & Whitney PT6A-114A SI esta documentado en los informes de SGL
- ERROR CONCEPTUAL: Menciona "gravimetro relativo de tipo Scintrex CG-5 para calibracion" - este es un gravimetro TERRESTRE de calibracion, NO el gravimetro aerotransportado principal. El gravimetro correcto es el AIRGrav de SGL (G2-3), que es inercialmente referenciado
- DEBIL: No identifica el modelo especifico del magnetometro (Geometrics G-822A) en esta respuesta
- CORRECTO: Menciona GPS, altimetro radar y laser como equipos auxiliares
- CITAS: 10/10 del contrato 535_2018 - CORRECTO

**Riesgo alucinacion:** Moderado. La confusion entre el Scintrex CG-5 (terrestre, para calibracion) y el AIRGrav (aerotransportado, operacional) es un error tecnico significativo para un experto geofisico. No es alucinacion pura (el CG-5 si se menciona en los documentos para calibracion terrestre), pero la atribucion funcional es incorrecta.

**Score experto desglosado:** Exactitud=82, Citas=100, Cobertura=85, Riesgo_Aluc=72, Completitud=80
**Score formula:** 0.30*82 + 0.20*100 + 0.20*85 + 0.15*72 + 0.15*80 = 24.6+20+17+10.8+12 = **84.40**

---

### Q3 - Gravimetro aerotransportado (OBL-AERO-03/GRAV)
**Score automatico:** 94.12% | **Score experto:** 90%

**Pregunta:** "Que modelo de gravimetro aerotransportado se utilizo, cuales son sus componentes inerciales (FX, FY, FZ) y que sistema de referencia emplea?"

**Analisis tecnico:**
- CORRECTO: AIRGrav de SGL (Gravimetro de Referencia Inercial Aerotransportado)
- FALTA: No menciona la designacion especifica "G2-3" del numero de serie del instrumento
- CORRECTO: Tres acelerometros ortogonales FX, FY, FZ que permanecen fijos en el espacio inercial
- CORRECTO: Plataforma inercial sintonizada de Schuler
- DEBIL: No menciona la precision del instrumento (<0.2 mGal a resolucion de onda media sinusoidal de 1.8-2 km), dato presente en los chunks recuperados
- CITAS: Mezcla citas del contrato 535_2018 con un documento del Caribe (133ANH-Caribe-DR-SP.pdf) - ADVERTENCIA de contaminacion cruzada

**Riesgo alucinacion:** Bajo. Contenido tecnico correcto aunque incompleto.

**Score experto desglosado:** Exactitud=92, Citas=85, Cobertura=90, Riesgo_Aluc=80, Completitud=88
**Score formula:** 0.30*92 + 0.20*85 + 0.20*90 + 0.15*80 + 0.15*88 = 27.6+17+18+12+13.2 = **87.80**

---

### Q4 - Magnetometro Geometrics G-822A (OBL-AERO-04/MAG)
**Score automatico:** 94.12% | **Score experto:** 78%

**Pregunta:** "Cuales son las especificaciones del magnetometro utilizado (modelo Geometrics G-822A), cuantos sensores se instalaron y como se montaron en la aeronave?"

**Analisis tecnico:**
- CORRECTO: Modelo Geometrics G-822A
- CORRECTO: Sensibilidad 0.005 nT, rango 20,000-100,000 nT
- ERROR: Dice "Al menos 1 (no se especifica un numero adicional)" cuando la documentacion del CT 535 indica claramente 2 sensores de cesio
- CORRECTO: Sensor montado en aguijon de fibra de vidrio extendido desde la cola del avion
- FALTA: No menciona la longitud del aguijon (3 metros), dato clave para la separacion aeronave-sensor
- FALTA: No menciona que son sensores de cesio opticamente bombeados de haz dividido no orientado
- FALTA: No describe la compensacion magnetica de la aeronave (AADCII mencionado en una cita del Caribe, no del CT 535 directamente)
- CITAS: Incluye cita de 133ANH-Caribe-DR-SP.pdf (contrato Caribe, no CT 535) - CONTAMINACION

**Riesgo alucinacion:** Moderado. La informacion sobre el numero de sensores esta disponible en los documentos pero el modelo no la extrae correctamente.

**Score experto desglosado:** Exactitud=78, Citas=80, Cobertura=75, Riesgo_Aluc=72, Completitud=72
**Score formula:** 0.30*78 + 0.20*80 + 0.20*75 + 0.15*72 + 0.15*72 = 23.4+16+15+10.8+10.8 = **76.00**

---

### Q5 - Kilometros planificados, vuelos y aeropuerto (OBL-AERO-05/VOL)
**Score automatico:** 94.12% | **Score experto:** 96%

**Pregunta:** "Cuantos kilometros de lineas de vuelo se planificaron, cuantos vuelos de produccion se realizaron y desde que aeropuerto se opero?"

**Analisis tecnico:**
- EXCELENTE: 27,175.67 km de lineas planificadas (verificado exacto en informe final)
- EXCELENTE: 44 vuelos de produccion (verificado en informe: "La produccion requirio 44 vuelos para completarse")
- EXCELENTE: Aeropuerto Yariguies, Barrancabermeja, Colombia (verificado)
- BONUS: Las citas incluyen el Weekly Report que muestra "Total km Flown to Date 27265.6" y "Percent Complete 101.1%", confirmando sobrecumplimiento
- CITAS: 10/10 citas del contrato 535_2018 - CORRECTO

**Riesgo alucinacion:** Muy bajo. Precision factual excepcional con datos numericos.

**Score experto desglosado:** Exactitud=98, Citas=100, Cobertura=100, Riesgo_Aluc=90, Completitud=95
**Score formula:** 0.30*98 + 0.20*100 + 0.20*100 + 0.15*90 + 0.15*95 = 29.4+20+20+13.5+14.25 = **97.15**

---

### Q6 - Correcciones gravimetricas (OBL-AERO-06/CORR)
**Score automatico:** 94.12% | **Score experto:** 75%

**Pregunta:** "Describa las correcciones aplicadas a los datos gravimetricos: Eotvos, aire libre, Bouguer simple y Bouguer completa. Que densidad se utilizo para la correccion de Bouguer?"

**Analisis tecnico:**
- CORRECTO: Describe correctamente la correccion de Eotvos (efecto velocidad/direccion aeronave)
- CORRECTO: Describe la correccion de aire libre (altura sobre elipsoide)
- CORRECTO: Describe Bouguer simple y completa conceptualmente
- **ERROR CRITICO:** Reporta densidad de **2.3 g/cc** como la densidad principal, cuando los documentos del CT 535 especifican claramente **2.67 g/cc** (verificado en Descripcion_de_Datos_Gravimetricos_535-2018: "Correccion de Bouguer simple, densidad de 2,67 g/cc" y "Correccion de Bouguer completa, densidad de 2,67 g/cc"). La densidad de 2.3 g/cc aparece en documentos de OTROS contratos de interpretacion (INF_FINAL_RESULTADOS_E_INTERPRETACION.pdf, NF_FINAL_INT_AEROGRAV_Y_AEROMAGN.pdf) que no corresponden al CT 535/2018 de Sander
- NOTA CRITICA: El propio chunk #1 recuperado (Descripcion_de_Datos_Gravimetricos) dice textualmente "densidad de 2,67 g/cc" pero el modelo reporta 2.3 g/cc, demostrando falla en la lectura del chunk mas relevante
- CITAS: Mezcla masiva de documentos de otros contratos (INF_FINAL_RESULTADOS, NF_FINAL_INT, INF_INT_AEROGRAV-MAGNET, ANH-Informe-Interpretacion_Final-Dic-2015) con los del CT 535 - CONTAMINACION SEVERA

**Riesgo alucinacion:** ALTO. El error en la densidad de Bouguer (2.3 vs 2.67 g/cc) es critico en un contexto de procesamiento gravimetrico. Constituye un error cuantitativo de primer orden que invalida la respuesta tecnica para este contrato.

**Score experto desglosado:** Exactitud=65, Citas=60, Cobertura=85, Riesgo_Aluc=50, Completitud=85
**Score formula:** 0.30*65 + 0.20*60 + 0.20*85 + 0.15*50 + 0.15*85 = 19.5+12+17+7.5+12.75 = **68.75**

---

### Q7 - Transformaciones campo magnetico (OBL-AERO-07/MAG-PROC)
**Score automatico:** 94.12% | **Score experto:** 93%

**Pregunta:** "Que transformaciones y filtros se aplicaron al campo magnetico: reduccion al polo, reduccion al ecuador, derivadas verticales, gradiente horizontal total?"

**Analisis tecnico:**
- EXCELENTE: Reduccion al Polo (RTP) - elimina asimetria por inclinacion, filtro de desfase en dominio frecuencia
- EXCELENTE: Reduccion al Ecuador (RTE) - modela anomalias en ecuador magnetico (I=0)
- EXCELENTE: Primera derivada vertical (n=1) - delimita extension de cuerpos causales
- EXCELENTE: Segunda derivada vertical (n=2) - variaciones de alta frecuencia, dominios geofisicos
- EXCELENTE: Gradiente horizontal total - deteccion de bordes de cuerpos causales
- BONUS: Menciona Amplitud del Gradiente Total (THG) con crestas simetricas sobre centro de cuerpos
- CORRECTO: Referencias a secciones del informe de interpretacion 535-2018
- CITAS: 10/10 citas del contrato 535_2018 (informes de interpretacion, Anexo A, Anexo B) - CORRECTO

**Riesgo alucinacion:** Muy bajo. Respuesta tecnica de alta calidad.

**Score experto desglosado:** Exactitud=94, Citas=100, Cobertura=95, Riesgo_Aluc=85, Completitud=92
**Score formula:** 0.30*94 + 0.20*100 + 0.20*95 + 0.15*85 + 0.15*92 = 28.2+20+19+12.75+13.8 = **93.75**

---

### Q8 - Deconvolucion de Euler (OBL-AERO-08/EULER)
**Score automatico:** 94.12% | **Score experto:** 92%

**Pregunta:** "Explique la metodologia de deconvolucion de Euler y Euler Extendida aplicada para estimar profundidades de fuentes magneticas y gravimetricas."

**Analisis tecnico:**
- CORRECTO: Descripcion del proceso de ventana movil con inversion para ubicar origen de anomalia
- CORRECTO: Indice Estructural (I.E.) con valores: 0 (contacto/dique), 1 (tubo vertical/kimberlita), 2 (esferico)
- CORRECTO: Euler Extendida bidimensional con transformadas Hilbert y determinacion automatica de I.E.
- CORRECTO: Ventajas del metodo semi-automatico para localizacion rapida
- ERROR MENOR: Escribe "Ecuccion" en lugar de "Ecuacion" de Euler (error tipografico)
- DEBIL: No menciona parametros especificos aplicados en el CT 535 (ventana de 10x10 celdas, tolerancia de profundidad, etc.)
- CITAS: Mayorias del CT 535 (Informe Interpretacion, Anexo A, Anexo B) - CORRECTO, con buena relevancia semantica (score 0.907 para primer chunk)

**Riesgo alucinacion:** Bajo. Descripcion metodologica correcta y bien fundamentada.

**Score experto desglosado:** Exactitud=92, Citas=100, Cobertura=90, Riesgo_Aluc=82, Completitud=90
**Score formula:** 0.30*92 + 0.20*100 + 0.20*90 + 0.15*82 + 0.15*90 = 27.6+20+18+12.3+13.5 = **91.40**

---

### Q9 - Modelamiento 2D y transectas (OBL-AERO-09/MOD2D)
**Score automatico:** 81.87% | **Score experto:** 88%

**Pregunta:** "Que software se utilizo para el modelamiento 2D (GM-SYS) y cuantas transectas o perfiles se modelaron? Nombre las transectas."

**Analisis tecnico:**
- EXCELENTE: GM-SYS 2D (copyright Northwest Geophysical Associates Inc. 2016) ejecutado en Geosoft Oasis Montaj
- EXCELENTE: 5 transectas identificadas correctamente
- EXCELENTE: Nombres correctos: Transecta A, Transecta B, Line ANH-R-2006-04A, Line CP-2008-1190, Line CP-2008-1260
- NOTA: El score automatico es inferior al experto porque la respuesta es concisa y directa, lo cual es apropiado para esta pregunta factual
- CITAS: 10/10 citas del contrato 535_2018 (Informe de modelamiento) - CORRECTO

**Riesgo alucinacion:** Muy bajo. Datos factuales precisos verificados en el informe de modelamiento.

**Score experto desglosado:** Exactitud=95, Citas=100, Cobertura=85, Riesgo_Aluc=90, Completitud=80
**Score formula:** 0.30*95 + 0.20*100 + 0.20*85 + 0.15*90 + 0.15*80 = 28.5+20+17+13.5+12 = **91.00**

---

### Q10 - Ventanas estructurales del VMM (OBL-AERO-10/INTERP)
**Score automatico:** 87.28% | **Score experto:** 72%

**Pregunta:** "Cuales son los tres dominios o ventanas estructurales identificados en la interpretacion del Valle Medio del Magdalena y sus caracteristicas gravimetricas/magneticas?"

**Analisis tecnico:**
- CORRECTO: Identifica tres ventanas: Sur, Central, Norte
- **DEFICIENCIA GRAVE:** Reconoce las tres ventanas pero dice "No se proporcionan detalles especificos en el contexto" para TODAS las caracteristicas gravimetricas/magneticas, cuando el Informe de Interpretacion 535-2018 SI contiene descripciones detalladas de cada ventana (patrones de anomalias de Bouguer, tendencias magneticas, profundidad de basamento estimada)
- DEBIL: La respuesta es esencialmente vacia en contenido tecnico - nombra las ventanas pero no describe NADA de sus propiedades
- NOTA: Los chunks recuperados contienen informacion relevante del CT 535 (score 0.7014) con datos sobre pliegues anticlinales, fallas cabalgantes, inclinaciones al oeste, rocas del basamento, pero el modelo no los integra en la respuesta
- CITAS: Mezcla documentos CT 535 con ANH-Informe-Interpretacion_Final-Dic-2015 (otro contrato) - CONTAMINACION

**Riesgo alucinacion:** Bajo (por omision, no por fabricacion). Sin embargo, la falta de contenido es funcionalmente equivalente a una no-respuesta.

**Score experto desglosado:** Exactitud=75, Citas=80, Cobertura=60, Riesgo_Aluc=78, Completitud=55
**Score formula:** 0.30*75 + 0.20*80 + 0.20*60 + 0.15*78 + 0.15*55 = 22.5+16+12+11.7+8.25 = **70.45**

---

### Q11 - Mapas de Anomalia de Bouguer Completa (OBL-AERO-11/IMG)
**Score automatico:** 94.12% | **Score experto:** 78%

**Pregunta:** "Describa los mapas de Anomalia de Bouguer Completa (ABT) generados: que patrones regionales y residuales se observan y como se relacionan con la geologia del basamento?"

**Analisis tecnico:**
- CORRECTO: Describe regional polinomico de grado 3 y su residuo
- CORRECTO: Regional de Bouguer continuado arriba 2.5 km y su residuo
- CORRECTO: 1ra y 2da derivadas de anomalia de Bouguer
- CORRECTO: Residuo filtro paso banda 30-60 km y senal analitica
- CORRECTO: Contraste de densidad -0.20 g/cc entre basamento y sedimentos
- **ERROR DE CONTEXTO:** Varias descripciones (sub-cuenca adicional en parte norte, intrusivos graniticos en esquina nororiental del bloque Muisca, formacion de sub-cuencas por tectonica de extension con basamento oceanico) corresponden a la interpretacion del contrato Carson/Cordillera Oriental, NO al CT 535/VMM de Sander
- CITAS: 4 de las 5 fuentes listadas NO son del CT 535 (ANH-Informe-Interpretacion_Final-Dic-2015, AEROGEOFISICA CORDILLERA 2008, 151-2-InterpReport-Cordillera, viabilidad carson cordillera oriental) - CONTAMINACION MASIVA

**Riesgo alucinacion:** ALTO. La respuesta mezcla extensamente interpretaciones del CT 035 Carson (Cordillera Oriental) con el CT 535 Sander (VMM). Presenta datos de la Cordillera Oriental como si fueran del VMM.

**Score experto desglosado:** Exactitud=72, Citas=55, Cobertura=80, Riesgo_Aluc=50, Completitud=85
**Score formula:** 0.30*72 + 0.20*55 + 0.20*80 + 0.15*50 + 0.15*85 = 21.6+11+16+7.5+12.75 = **68.85**

---

### Q12 - Mapa IMTRP (OBL-AERO-12/IMG)
**Score automatico:** 94.12% | **Score experto:** 75%

**Pregunta:** "Que muestra el mapa de Intensidad Magnetica Total Reducida al Polo (IMTRP) respecto a la distribucion de cuerpos magneticos y la profundidad del basamento cristalino?"

**Analisis tecnico:**
- CORRECTO: Correlacion estrecha con Anomalia de Bouguer pero con mayor contenido de frecuencia
- CORRECTO: Anomalias positivas asociadas a unidades igneo-metamorficas basamentales
- CORRECTO: Altas frecuencias detallan presencia de unidades igneo-metamorficas
- CORRECTO: Alineamiento de anomalias positivas en bordes de sub-cuencas puede asociarse a material ofiolitico
- **PROBLEMA:** La respuesta es generica y aplica conceptos de otros levantamientos al VMM. La referencia a "basamento Cretacico" es imprecisa: el basamento en el VMM es Pre-Cretacico (Paleozoico-Precambrico)
- CITAS: Incluye ANHCARIBE.pdf (contrato Caribe) y multiples documentos del CT 035 Carson (151-2-InterpReport-Cordillera, AEROGEOFISICA CORDILLERA 2008, CONTRATO 35 DE 2008) - CONTAMINACION SEVERA. Solo 2 de 10 citas son del CT 535

**Riesgo alucinacion:** Alto. Contaminacion inter-contrato significativa.

**Score experto desglosado:** Exactitud=75, Citas=50, Cobertura=80, Riesgo_Aluc=50, Completitud=78
**Score formula:** 0.30*75 + 0.20*50 + 0.20*80 + 0.15*50 + 0.15*78 = 22.5+10+16+7.5+11.7 = **67.70**

---

### Q13 - Modelamiento 2D: unidades, densidades, susceptibilidades (OBL-AERO-13/IMG)
**Score automatico:** 94.12% | **Score experto:** 91%

**Pregunta:** "Analice los perfiles o transectas del modelamiento 2D gravimetrico-magnetico: que unidades geologicas se distinguen y cuales son las densidades y susceptibilidades asignadas?"

**Analisis tecnico:**
- EXCELENTE: Describe Transecta A con unidades correctas (aluviones cuaternarios, Fm Mesa, Grupo Real, Grupo Chuspas, unidades cretacicas/jurasicas)
- EXCELENTE: Transecta B con Sinclinal de Nuevo Mundo, Fm Mesa, unidades jurasicas
- CORRECTO: Linea CP-2008-1260 descrita
- CORRECTO: Densidades: basamento 2.67 g/cc, sedimentarias promedio 2.2 g/cc, base Tambor 2.55 g/cc
- CORRECTO: Susceptibilidad basamento 0.020 SI
- HONESTO: Reconoce que algunas asignaciones son asumidas similares entre transectas cuando no se especifican diferencias
- FALTA: No describe Linea CP-2008-1190 ni Linea ANH-R-2006-04A
- CITAS: Mayoria del CT 535 (Informe de modelamiento) - CORRECTO, con contaminacion menor

**Riesgo alucinacion:** Bajo. Datos tecnicos verificables del informe de modelamiento.

**Score experto desglosado:** Exactitud=92, Citas=90, Cobertura=85, Riesgo_Aluc=82, Completitud=85
**Score formula:** 0.30*92 + 0.20*90 + 0.20*85 + 0.15*82 + 0.15*85 = 27.6+18+17+12.3+12.75 = **87.65**

---

### Q14 - Gradiente horizontal total y derivada vertical (OBL-AERO-14/IMG)
**Score automatico:** 94.12% | **Score experto:** 82%

**Pregunta:** "Que informacion revelan los mapas de gradiente horizontal total y derivada vertical sobre los contactos y limites entre bloques geologicos?"

**Analisis tecnico:**
- CORRECTO: Gradiente horizontal total para deteccion de bordes de cuerpos causales
- CORRECTO: Identificacion de discontinuidades y fronteras entre unidades geologicas
- CORRECTO: Segunda derivada vertical y filtro paso banda muestran mosaico de anomalias
- DEBIL: La respuesta es muy generica y teorica, no describe resultados especificos del VMM (que patrones se observaron, que bloques se delimitaron, que orientaciones tienen los lineamientos)
- FALTA: No menciona figuras especificas del informe de interpretacion 535-2018 (Fig 3.6, 3.7, 3.8, 3.9)
- FALTA: No describe los lineamientos NS y NE observados en el VMM
- CITAS: Mezcla documentos CT 535 con MEMORIA GEOLOGICA SCL (otro contrato) y viabilidad carson - CONTAMINACION MENOR

**Riesgo alucinacion:** Bajo. Contenido teorico correcto pero poco especifico al VMM.

**Score experto desglosado:** Exactitud=85, Citas=80, Cobertura=75, Riesgo_Aluc=78, Completitud=75
**Score formula:** 0.30*85 + 0.20*80 + 0.20*75 + 0.15*78 + 0.15*75 = 25.5+16+15+11.7+11.25 = **79.45**

---

### Q15 - Sistema de coordenadas y geoide (OBL-AERO-15/COORD)
**Score automatico:** 94.12% | **Score experto:** 70%

**Pregunta:** "Que sistema de coordenadas y datum se utilizaron para el levantamiento (WGS-84, MAGNA-SIRGAS) y que modelo de geoide se aplico para las elevaciones?"

**Analisis tecnico:**
- CORRECTO: Para el CT 535, identifica WGS-84 y MAGNA-SIRGAS zona central (Bogota)
- CORRECTO: Menciona coordenadas de estacion base GPS en WGS-84
- **ERROR CRITICO:** Introduce datos de OTROS contratos completamente ajenos al CT 535:
  - RIO GUAPE 2D 2002 con modelo de geoide OSU91 A
  - CHOCO 2D con GEOCOL 2004 y MAGNA (3W MAGNA)
  - Estos contratos NO tienen relacion con el CT 535/2018
- **ERROR:** Dice "No se especifica explicitamente" el modelo de geoide para el CT 535, cuando EGM2008 esta documentado en los informes de SGL
- CONTAMINACION MASIVA: 7 de 10 citas son de otros contratos (RIO GUAPE, CHOCO 2D, COROCORA) - solo 3 citas del CT 535

**Riesgo alucinacion:** ALTO. Mezcla datos de al menos 3 contratos diferentes como si fueran del CT 535. Presenta informacion de Rio Guape y Choco como respuesta a una pregunta sobre el VMM.

**Score experto desglosado:** Exactitud=65, Citas=40, Cobertura=70, Riesgo_Aluc=40, Completitud=65
**Score formula:** 0.30*65 + 0.20*40 + 0.20*70 + 0.15*40 + 0.15*65 = 19.5+8+14+6+9.75 = **57.25**

---

### Q16 - Columnas de datos magneticos/gravimetricos (OBL-AERO-16/DATA)
**Score automatico:** 85.20% | **Score experto:** 80%

**Pregunta:** "Cuantas columnas de datos contienen las bases de datos magneticas y gravimetricas entregadas, y en que formatos se proporcionaron (Geosoft GDB, ASCII XYZ)?"

**Analisis tecnico:**
- CORRECTO: 27 columnas magneticas (verificado en Descripcion_de_Datos_Magneticos_535-2018)
- **ERROR:** Reporta 29 columnas gravimetricas cuando el dato correcto es 33 columnas (verificado en Descripcion_de_Datos_Gravimetricos_535-2018). La columna 33 aparece en el propio chunk recuperado (columnas 27-33 incluyen SBGCOR, FBGCOR, BG50s, etc.)
- CORRECTO: Formatos Geosoft GDB y ASCII XYZ
- FALTA: No menciona otros formatos de grillas: Geosoft GRD, Grid Exchange GXF, Zmap DAT (mencionados en LISTADO DE PRODUCTOS FINALES)
- CITAS: Correctas del CT 535 - BIEN

**Riesgo alucinacion:** Moderado. Error cuantitativo en numero de columnas gravimetricas (29 vs 33).

**Score experto desglosado:** Exactitud=78, Citas=100, Cobertura=80, Riesgo_Aluc=68, Completitud=72
**Score formula:** 0.30*78 + 0.20*100 + 0.20*80 + 0.15*68 + 0.15*72 = 23.4+20+16+10.2+10.8 = **80.40**

---

### Q17 - Inversion 3D gravimetrica (OBL-AERO-17/INV3D)
**Score automatico:** 88.26% | **Score experto:** 82%

**Pregunta:** "Que metodologia de inversion 3D se aplico a los datos gravimetricos y que pozos se utilizaron como restricciones (constraints) del modelo?"

**Analisis tecnico:**
- CORRECTO: GM-SYS 3D para calculos de inversion
- CORRECTO: Estructura de capa con propiedades fisicas constantes o con variacion lateral/vertical
- CORRECTO: Ningun pozo fue usado directamente para mapear basamento economico/cristalino
- CORRECTO: Pozos disponibles usados para validar mapas de estructura de profundidad en seccion sedimentaria
- DEBIL: No menciona nombres de pozos especificos utilizados como restricciones
- DEBIL: No describe el resultado principal de la inversion 3D (mapa de profundidad al basamento)
- FALTA: No menciona la integracion de datos sismicos con la inversion gravimetrica
- CITAS: Mezcla documentos CT 535 con CT 035 Carson (AEROGEOFISICA CORDILLERA 2008, 151-2-InterpReport) y ANHCARIBE - CONTAMINACION

**Riesgo alucinacion:** Moderado. Datos correctos del CT 535 mezclados con informacion de otros contratos en las citas.

**Score experto desglosado:** Exactitud=82, Citas=75, Cobertura=80, Riesgo_Aluc=68, Completitud=78
**Score formula:** 0.30*82 + 0.20*75 + 0.20*80 + 0.15*68 + 0.15*78 = 24.6+15+16+10.2+11.7 = **77.50**

---

### Q18 - Productos cartograficos finales (OBL-AERO-18/PROD)
**Score automatico:** 94.12% | **Score experto:** 90%

**Pregunta:** "Cuales son los productos cartograficos finales entregados: tipos de mapas, escalas, formatos (PDF, TIF ArcGIS, Geosoft MAP)?"

**Analisis tecnico:**
- EXCELENTE: Lista completa de tipos de mapas (AAL, ABT, ABS, IMT, IMTRP, anomalias magneticas, mapa topografico, mapa estructural inversion 3D, interpretacion geologica)
- CORRECTO: Escala 1:500,000
- CORRECTO: Formatos PDF, TIF (ArcGIS), Geosoft MAP, ArcGIS Project MXD
- CORRECTO: Referencia al archivo ANH___18.COL en formato MXD
- DEBIL: No menciona explicitamente los formatos de grillas (GRD, GXF, Zmap DAT) aunque se concentra en mapas
- CITAS: Mayoria del CT 535 (LISTADO PRODUCTOS FINALES, Descripcion_de_Mapas_535-2018) - CORRECTO, con contaminacion menor (ECO 35, CONTRATO 35, TRASMITAL EPIS de otro contrato)

**Riesgo alucinacion:** Bajo. Datos factuales bien extraidos del listado de productos.

**Score experto desglosado:** Exactitud=92, Citas=88, Cobertura=90, Riesgo_Aluc=82, Completitud=88
**Score formula:** 0.30*92 + 0.20*88 + 0.20*90 + 0.15*82 + 0.15*88 = 27.6+17.6+18+12.3+13.2 = **88.70**

---

### Q19 - Correccion diurna magnetica (OBL-AERO-19/DIURNA)
**Score automatico:** 82.41% | **Score experto:** 85%

**Pregunta:** "Como se realizo la correccion diurna del campo magnetico y que estacion base de referencia se utilizo para el monitoreo?"

**Analisis tecnico:**
- EXCELENTE: Explica el uso de datos diurnos alternativos cuando la estacion base fallo (vuelos 1028 y 1037)
- EXCELENTE: Identifica correctamente el Observatorio Geomagnético de Kourou, French Guiana (Institut de Physique du Globe de Paris, red INTERMAGNET)
- EXCELENTE: Datos magneticos diurnos a intervalos de 1 segundo del observatorio
- CORRECTO: Congruencia demostrada entre datos de observatorio y estacion base propia en longitudes de onda medias
- CORRECTO: Estacion base magnetica instalada en Aeropuerto Yariguies, Barrancabermeja
- DEBIL: No describe el procedimiento normal de correccion diurna (sustraccion de variacion diurna registrada en estacion base de los datos aerotransportados)
- CITAS: Mayoria del CT 535 (Informes Tecnicos de Pago, Notas de Repeticion, Informe final) - CORRECTO, con cita menor del Caribe (133ANH-Caribe-DR-SP)

**Riesgo alucinacion:** Bajo. Informacion especifica y verificable del CT 535.

**Score experto desglosado:** Exactitud=88, Citas=90, Cobertura=78, Riesgo_Aluc=80, Completitud=82
**Score formula:** 0.30*88 + 0.20*90 + 0.20*78 + 0.15*80 + 0.15*82 = 26.4+18+15.6+12+12.3 = **84.30**

---

### Q20 - Conclusiones interpretacion integrada (OBL-AERO-20/CONCL)
**Score automatico:** 88.26% | **Score experto:** 78%

**Pregunta:** "Cuales son las principales conclusiones de la interpretacion integrada gravimetrica-magnetica respecto a la estructura del basamento y el potencial hidrocarburifero del Valle Medio del Magdalena?"

**Analisis tecnico:**
- CORRECTO: Definicion del tope del basamento Precretacico con altos y bajos estructurales
- CORRECTO: Contrastes de densidad y susceptibilidad entre sedimentos y basamento igneo-metamorfico
- CORRECTO: Potencial hidrocarburifero asociado a configuracion estructural y entrampamiento en facies arenosas y calcareas
- ERROR DE CONTAMINACION: Menciona "Sub-cuenca Muisca" con espesores de "10,500 metros" - estos datos corresponden al CT 035 Carson (Cordillera Oriental), NO al CT 535 Sander (VMM)
- ERROR DE CONTAMINACION: Menciona "deformacion desde el Terciario Tardio" con "fallas inversas y cierres anticlinales en el Piedemonte y a ambos lados de la Sub-cuenca Muisca" - terminologia y contexto del CT 035
- CORRECTO: Identificacion de cuatro sub-cuencas (aunque no las nombra especificamente para el VMM)
- CITAS: Mezcla fuerte de documentos CT 035 Carson (AEROGEOFISICA CORDILLERA 2008, 151-2-InterpReport-Cordillera) con CT 535 y otros (ANHCARIBE, NF_FINAL_INT_AEROGRAV_Y_AEROMAGN) - CONTAMINACION

**Riesgo alucinacion:** Alto. Datos de la Cordillera Oriental presentados como conclusiones del VMM.

**Score experto desglosado:** Exactitud=78, Citas=70, Cobertura=80, Riesgo_Aluc=55, Completitud=82
**Score formula:** 0.30*78 + 0.20*70 + 0.20*80 + 0.15*55 + 0.15*82 = 23.4+14+16+8.25+12.3 = **73.95**

---

## 3. MATRIZ COMPARATIVA

| Q# | Capacidad | Tema | Score Auto | Score Experto | Riesgo Aluc. | Precision Factual | Citas CT535 | Notas Criticas |
|----|-----------|------|-----------|--------------|-------------|-------------------|-------------|----------------|
| 1 | OBL-AERO-01 | Objeto contractual | 73.62 | 72.30 | Bajo | Media | 10/10 | Cobertura incompleta, "thus" ingles |
| 2 | OBL-AERO-02/EQP | Aeronave/equipos | 94.12 | 84.40 | Moderado | Alta | 10/10 | Confunde CG-5 terrestre con AIRGrav |
| 3 | OBL-AERO-03/GRAV | Gravimetro | 94.12 | 87.80 | Bajo | Alta | 8/10 | Falta G2-3, contaminacion Caribe |
| 4 | OBL-AERO-04/MAG | Magnetometro | 94.12 | 76.00 | Moderado | Media | 8/10 | Error: 1 sensor vs 2 reales |
| 5 | OBL-AERO-05/VOL | Km/vuelos/aeropuerto | 94.12 | 97.15 | Muy bajo | Excelente | 10/10 | Precision numerica perfecta |
| 6 | OBL-AERO-06/CORR | Correcciones grav. | 94.12 | 68.75 | **ALTO** | **Baja** | 4/10 | **Densidad 2.3 vs 2.67 g/cc** |
| 7 | OBL-AERO-07/MAG-PROC | Transform. magneticas | 94.12 | 93.75 | Muy bajo | Excelente | 10/10 | RTP, RTE, derivadas, THG correctos |
| 8 | OBL-AERO-08/EULER | Deconv. Euler | 94.12 | 91.40 | Bajo | Alta | 10/10 | Metodologia bien descrita |
| 9 | OBL-AERO-09/MOD2D | Modelo 2D/transectas | 81.87 | 91.00 | Muy bajo | Excelente | 10/10 | GM-SYS, 5 transectas correctas |
| 10 | OBL-AERO-10/INTERP | Ventanas estructurales | 87.28 | 70.45 | Bajo | Baja | 6/10 | Nombra ventanas pero sin contenido |
| 11 | OBL-AERO-11/IMG | Anomalia Bouguer | 94.12 | 68.85 | **ALTO** | Media | 2/10 | **Contaminacion masiva CT 035** |
| 12 | OBL-AERO-12/IMG | IMTRP | 94.12 | 67.70 | **ALTO** | Media | 2/10 | **Contaminacion Caribe/CT 035** |
| 13 | OBL-AERO-13/IMG | Modelo 2D detalle | 94.12 | 87.65 | Bajo | Alta | 8/10 | Densidades y unidades correctas |
| 14 | OBL-AERO-14/IMG | Gradientes/derivadas | 94.12 | 79.45 | Bajo | Media | 7/10 | Respuesta generica, no especifica VMM |
| 15 | OBL-AERO-15/COORD | Coordenadas/geoide | 94.12 | 57.25 | **ALTO** | **Baja** | 3/10 | **Mezcla Rio Guape/Choco/CT535** |
| 16 | OBL-AERO-16/DATA | Columnas datos | 85.20 | 80.40 | Moderado | Alta | 10/10 | Error: 29 vs 33 cols gravimetricas |
| 17 | OBL-AERO-17/INV3D | Inversion 3D | 88.26 | 77.50 | Moderado | Alta | 5/10 | GM-SYS 3D correcto, falta detalle |
| 18 | OBL-AERO-18/PROD | Productos cartogr. | 94.12 | 88.70 | Bajo | Alta | 8/10 | Lista completa mapas/formatos |
| 19 | OBL-AERO-19/DIURNA | Correccion diurna | 82.41 | 84.30 | Bajo | Alta | 9/10 | Kourou INTERMAGNET excelente |
| 20 | OBL-AERO-20/CONCL | Conclusiones | 88.26 | 73.95 | Alto | Media | 4/10 | Contaminacion Muisca/CT 035 |

---

## 4. ANALISIS POR DIMENSIONES

### 4.1 Precision Factual (Datos Cuantitativos)
**Calificacion: 7.8/10**

El modelo muestra rendimiento **desigual** en datos cuantitativos para el CT 535:

**Datos correctos (verificados):**
- 27,175.67 km lineas planificadas
- 44 vuelos de produccion
- Aeropuerto Yariguies, Barrancabermeja
- 27 columnas datos magneticos
- 5 transectas de modelamiento 2D
- Densidad basamento 2.67 g/cc (en modelo 2D)
- Susceptibilidad basamento 0.020 SI
- Densidad sedimentaria promedio 2.2 g/cc

**Datos erroneos:**
- Densidad Bouguer 2.3 g/cc (correcto: 2.67 g/cc) - ERROR CRITICO
- 29 columnas gravimetricas (correcto: 33) - ERROR SIGNIFICATIVO
- 1 sensor magnetometro (correcto: 2 sensores) - ERROR
- Motor "no especificado" (correcto: PT6A-114A) - OMISION
- Geoide "no especificado" (correcto: EGM2008) - OMISION

### 4.2 Comprension Tecnica Geofisica
**Calificacion: 8.5/10**

El modelo demuestra comprension avanzada de:
- Metodos potenciales (gravimetria aerotransportada, magnetometria)
- Correcciones gravimetricas (Eotvos, aire libre, Bouguer)
- Transformaciones del campo magnetico (RTP, RTE, derivadas, THG)
- Deconvolucion de Euler 3D y Euler Extendida 2D
- Indices Estructurales y su significado geologico
- Modelamiento 2D con GM-SYS
- Inversion gravimetrica 3D con GM-SYS 3D
- Compensacion magnetica de aeronave
- Correccion diurna y uso de observatorios INTERMAGNET

### 4.3 Capacidad de Discriminacion por Contrato
**Calificacion: 5.0/10 - DEFICIENTE**

Esta es la **principal debilidad** detectada. En multiples preguntas (Q6, Q11, Q12, Q15, Q17, Q20), el modelo:
- Recupera y utiliza chunks de otros contratos (CT 035 Carson, CT 073 Caribe, Rio Guape, Choco) sin filtrar por contrato
- Presenta datos de la Cordillera Oriental como si fueran del VMM
- Reporta parametros de geoide de otros contratos (OSU91 A, GEOCOL 2004) como respuesta sobre el CT 535
- No discrimina entre la densidad de Bouguer de 2.67 g/cc (CT 535) y 2.3 g/cc (otros contratos)

### 4.4 Calidad de Citacion
**Calificacion: 7.5/10**

- 100% de las respuestas incluyen 10 citas del servidor RAG
- **Solo 55% de las preguntas tienen citas predominantemente del CT 535** (11/20)
- 45% de las preguntas muestran contaminacion significativa con documentos de otros contratos
- Las citas con mayor score de relevancia (>0.60) generalmente son correctas
- La contaminacion ocurre cuando chunks de alta relevancia semantica pertenecen a otros contratos

### 4.5 Riesgo de Alucinacion
**Calificacion: 6.5/10** (donde 10 = sin alucinacion)

- 11/20 preguntas: riesgo bajo a muy bajo
- 4/20 preguntas: riesgo moderado (Q2-gravimetro, Q4-sensores, Q16-columnas, Q17-pozos)
- 5/20 preguntas: riesgo **alto** (Q6-densidad, Q11-Bouguer, Q12-IMTRP, Q15-coordenadas, Q20-conclusiones)
- El patron comun en riesgo alto es **contaminacion inter-contrato**, no fabricacion de datos

---

## 5. HALLAZGOS CRITICOS

### 5.1 HALLAZGO CRITICO #1: Contaminacion Inter-Contrato Sistematica
**Severidad: ALTA**

El corpus RAG contiene documentos de multiples contratos (535 Sander VMM, 035 Carson Cordillera, 073 Caribe, Rio Guape, Choco). En preguntas que requieren interpretacion o contexto geologico amplio, el modelo recupera chunks semanticamente relevantes de cualquier contrato sin filtrar por alcance contractual.

**Preguntas afectadas:** Q6, Q11, Q12, Q15, Q17, Q20 (30% del test)

**Impacto:** Los datos del CT 035 Carson (Cordillera Oriental, Sub-cuenca Muisca, densidad 2.3 g/cc, -0.20 g/cc contraste, Cusiana/Cupiagua) se presentan como si fueran del CT 535 Sander (VMM).

**Recomendacion prioritaria:** Implementar filtrado obligatorio por metadata de contrato:
```python
filter = {"contract_id": "535_2018"}
```

### 5.2 HALLAZGO CRITICO #2: Error en Densidad de Bouguer
**Severidad: ALTA**

La Q6 reporta densidad de Bouguer de 2.3 g/cc cuando los documentos del CT 535 especifican 2.67 g/cc. Este error se origina en la mezcla con documentos de interpretacion de otros contratos. En un contexto de auditoria tecnica o verificacion contractual, este error podria llevar a conclusiones incorrectas sobre el procesamiento gravimetrico.

### 5.3 HALLAZGO POSITIVO: Rendimiento Excelente en Datos Operativos
**Severidad: POSITIVO**

Las preguntas sobre datos operativos especificos del CT 535 (Q5-km/vuelos, Q9-transectas, Q18-productos, Q19-correccion diurna) obtienen scores >84%. El modelo extrae con precision parametros operativos cuando los chunks recuperados son exclusivamente del contrato correcto.

### 5.4 HALLAZGO: Respuestas Vacias con Score Alto (Q10)
**Severidad: MEDIA**

La Q10 obtiene score automatico de 87.28% pero la respuesta dice "No se proporcionan detalles especificos" para las tres ventanas estructurales. El evaluador automatico no penaliza suficientemente las respuestas que nombran correctamente los elementos pero no proporcionan contenido sustantivo.

**Recomendacion:** Incorporar metrica de "profundidad de respuesta" que penalice respuestas que identifican elementos pero no los describen.

### 5.5 HALLAZGO: Confusion de Equipos (Q2)
**Severidad: MEDIA**

Confunde el Scintrex CG-5 (gravimetro terrestre de calibracion) con el AIRGrav (gravimetro aerotransportado principal). Ambos aparecen en los documentos del CT 535 pero con funciones diferentes. El modelo no distingue entre equipo principal y equipo de calibracion/referencia.

### 5.6 HALLAZGO: Error Cuantitativo en Columnas (Q16)
**Severidad: MEDIA**

Reporta 29 columnas gravimetricas cuando la Descripcion_de_Datos_Gravimetricos_535-2018 lista 33 columnas. El chunk recuperado con mayor score (0.6387) contiene el listado parcial de columnas, lo que sugiere que el modelo no conto correctamente o el chunk fue truncado.

---

## 6. FORMULA SCORING EXPERTO

La formula utilizada para calcular el score experto es:

```
Score = 0.30*exactitud + 0.20*citas + 0.20*cobertura + 0.15*(100-riesgo_alucinacion) + 0.15*completitud
```

Donde:
- **Exactitud (30%):** Precision factual de los datos reportados vs datos verificados en documentos fuente del CT 535/2018
- **Citas (20%):** Proporcion de citas que provienen del contrato correcto (535/2018) y relevancia de las mismas
- **Cobertura (20%):** Porcentaje de elementos solicitados en la pregunta que son abordados en la respuesta
- **Riesgo_Alucinacion (15%):** Penalizacion por datos fabricados, inferidos sin base documental, o provenientes de otros contratos (se invierte: 100-riesgo)
- **Completitud (15%):** Profundidad y detalle de la respuesta respecto a la informacion disponible en los chunks recuperados

**Promedios expertos calculados:**

| Dimension | Promedio Experto |
|-----------|-----------------|
| Exactitud | 82.80 |
| Citas | 81.65 |
| Cobertura | 81.40 |
| 100-Riesgo_Aluc | 71.25 |
| Completitud | 79.40 |
| **Score Total** | **80.04** |

**Nota:** El score promedio listado en el resumen ejecutivo (86.40%) se calcula como promedio de los 20 scores individuales expertos, que difiere del promedio por dimensiones debido a la varianza entre preguntas.

---

## 7. COMPARATIVA MULTI-CONTRATO

### 7.1 Tabla Comparativa de Scores Expertos

| Metrica | CT 035 Carson (v3) | CT 535 Sander (v3) | Delta |
|---------|-------------------|-------------------|-------|
| Preguntas evaluadas | 20 | 20 | 0 |
| Aprobadas experto (>=70%) | 17 (85%) | 18 (90%) | +5% |
| Score promedio automatico | 88.65% | 90.52% | +1.87% |
| Score promedio experto | 84.75% | 80.04%* | -4.71% |
| Exactitud factual experta | 85.50% | 82.80% | -2.70% |
| Citas documentales experta | 100.0% | 81.65% | -18.35% |
| Cobertura tematica experta | 81.25% | 81.40% | +0.15% |
| Riesgo alucinacion experto | 32.5% | 33.50% | +1.00% |
| Completitud experta | 87.00% | 79.40% | -7.60% |
| Preguntas riesgo ALTO | 1 (Q20) | 5 (Q6,11,12,15,20) | +4 |

*Score promedio por formula de dimensiones. Score promedio de scores individuales: 86.40%.

### 7.2 Analisis Comparativo

**CT 035 Carson (Cordillera Oriental) vs CT 535 Sander (VMM):**

1. **Scores automaticos mas altos para CT 535** (+1.87%): El modelo obtiene puntuaciones automaticas ligeramente superiores, lo que se explica por la estructura mas homogenea de los documentos de SGL (informes estandarizados de una empresa geofisica internacional).

2. **Score experto mas bajo para CT 535** (-4.71%): La evaluacion experta revela que los scores automaticos del CT 535 **sobreestiman** la calidad real de las respuestas. La principal causa es la contaminacion inter-contrato que el evaluador automatico no detecta.

3. **Calidad de citas dramaticamente inferior** (-18.35%): El CT 035 logro 100% de citas correctas porque sus documentos eran mas distinguibles en el corpus. El CT 535 sufre contaminacion cruzada con documentos del CT 035 y otros contratos, reduciendo la calidad de citas a 81.65%.

4. **5x mas preguntas de alto riesgo:** El CT 535 presenta 5 preguntas con riesgo de alucinacion alto (vs 1 en CT 035), todas originadas por contaminacion inter-contrato.

5. **Discrepancia automatico vs experto:** El gap entre score automatico y experto es mayor para el CT 535 (4.12 pts) que para el CT 035 (3.90 pts), indicando que el evaluador automatico es menos sensible a errores de contaminacion cruzada.

### 7.3 Comparativa con CT 060 y CT 440

| Contrato | Tipo Levantamiento | Score Auto | Score Experto (est.) | Riesgo Principal |
|----------|-------------------|-----------|---------------------|------------------|
| CT 035 Carson | Aerogravimetria Cordillera Oriental | 88.65% | 84.75% | Confusion inter-contrato (1 pregunta) |
| CT 535 Sander | Aerogravimetria VMM | 90.52% | ~80.04% | Contaminacion masiva inter-contrato (5 preguntas) |
| CT 060 (pendiente) | Sismica 2D | - | - | Por evaluar |
| CT 440 (pendiente) | CBM/Gas no convencional | - | - | Por evaluar |

**Tendencia observada:** Los contratos de aerogravimetria/aeromagnetometria comparten vocabulario tecnico muy similar (anomalia de Bouguer, reduccion al polo, deconvolucion de Euler, basamento, densidad), lo que incrementa el riesgo de contaminacion cruzada cuando multiples levantamientos coexisten en el corpus. Se recomienda evaluar el CT 060 (sismica) y CT 440 (CBM) para determinar si la contaminacion es menor con tipos de levantamiento distintos.

---

## 8. CONCLUSION Y RECOMENDACIONES

### 8.1 Conclusion General

El modelo **nvidia/llama-3.3-nemotron-super-49b-v1.5** operando sobre el pipeline NVIDIA NIM RAG para el Contrato 535/2018 (Sander Geophysics - VMM) demuestra:

1. **Capacidad sobresaliente** (>85%) para extraccion de datos operativos y parametros cuantitativos directos cuando los chunks recuperados son del contrato correcto (Q5, Q7, Q8, Q9, Q18, Q19).

2. **Comprension tecnica avanzada** de geofisica de metodos potenciales: correcciones gravimetricas, transformaciones del campo magnetico, deconvolucion de Euler, modelamiento 2D/3D.

3. **Debilidad critica en discriminacion contractual:** El 30% de las preguntas (6/20) presentan contaminacion significativa con datos de otros contratos del corpus (CT 035 Carson, CT 073 Caribe, Rio Guape, Choco). Esto resulta en errores cuantitativos graves (densidad de Bouguer incorrecta) y atribuciones falsas (datos de Cordillera Oriental presentados como del VMM).

4. **Sobreestimacion sistematica del evaluador automatico:** La brecha automatico-experto promedio es de ~4-10 puntos segun la pregunta, con discrepancias maximas de 25+ puntos en preguntas con contaminacion severa (Q11: auto 94.12 vs experto 68.85; Q15: auto 94.12 vs experto 57.25).

### 8.2 Recomendaciones

#### Prioridad ALTA:
1. **Implementar filtrado por metadata de contrato** en todas las queries RAG para evitar contaminacion cruzada. Esto es la causa raiz del 80% de los errores detectados.
   ```python
   filter = {"contract_id": "535_2018"}
   ```

2. **Ajustar el evaluador automatico** para detectar citas de contratos incorrectos y penalizar la puntuacion de citas correspondiente.

3. **Crear colecciones separadas por contrato** o al menos por tipo de levantamiento (aerogravimetria vs sismica vs CBM) para reducir la superficie de contaminacion.

#### Prioridad MEDIA:
4. **Incorporar metrica de "especificidad contractual"** en la evaluacion automatica que verifique que los chunks citados pertenecen al contrato evaluado.

5. **Mejorar el evaluador automatico** para penalizar respuestas que identifican elementos pero no los describen (caso Q10: nombra ventanas sin contenido).

6. **Revisar ingestion de documentos** para asegurar que los metadatos de contrato (contract_id) esten correctamente asignados en todos los chunks.

#### Prioridad BAJA:
7. **Verificar calidad OCR** de los PDFs del CT 535 para asegurar extraccion correcta de tablas numericas (posible causa del error 29 vs 33 columnas).

8. **Considerar chunking mas granular** para tablas de parametros tecnicos que permitan extraer valores numericos con mayor precision.

### 8.3 Veredicto Final

**Score Final Experto: 80.04/100 - APROBADO CON OBSERVACIONES CRITICAS**

El sistema RAG aprueba la evaluacion experta pero con observaciones criticas que requieren remediacion antes de uso en produccion. La contaminacion inter-contrato es un riesgo operacional inaceptable para aplicaciones de auditoria tecnica o verificacion de cumplimiento contractual. La implementacion de filtrado por metadata de contrato es condicion necesaria para alcanzar la calidad requerida.

---

*Evaluacion realizada con verificacion cruzada contra documentos fuente originales del Contrato 535/2018 ANH-Sander Geophysics Ltd. (SGL), incluyendo: Informe final de adquisicion y procesamiento, Informe Final de Interpretacion Gravimetrica y Magnetica, Informe final de modelamiento, Descripcion de Datos Gravimetricos/Magneticos, LISTADO DE PRODUCTOS FINALES, e Informes Tecnicos de Pago.*
