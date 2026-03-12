# Matriz de Pruebas NIM Avanzadas - Contrato 035/2008

| # | Pregunta | Capacidad evaluada | Criterio de aceptacion |
|---|----------|--------------------|------------------------|
| 1 | ¿Cuál fue el objeto del contrato ANH 035 de 2008, qué métodos geofísicos se ejecutaron y cuál fue el valor contractual? Responde con citas. | OBL-IA-01/02 | Incluye objeto, metodos geofisicos y valor contractual con al menos 1 cita. |
| 2 | ¿Cuántos kilómetros de gravimetría y magnetometría se adquirieron realmente en el contrato 035/2008 y cómo se comparan con lo planificado? | OBL-IA-01/02 | Reporta km gravimetricos y magneticos ejecutados y compara vs plan. |
| 3 | ¿Cuál fue el período exacto de adquisición (fecha de inicio y fin), cuántos vuelos se realizaron y qué aeronave se utilizó? | OBL-IA-01/02 | Incluye fechas de adquisicion, numero de vuelos y aeronave. |
| 4 | Resume las tres subcuencas interpretadas en el informe (Valle Medio del Magdalena, Muisca y Fosa Sub-Andina) con sus rangos de profundidad y su relevancia exploratoria. | OBL-IA-02 | Identifica 3 subcuencas con profundidades y relevancia exploratoria. |
| 5 | Explica por qué el informe interpreta la Subcuenca Muisca como un rift invertido y qué evidencias textuales o cartográficas respaldan esa interpretación. | OBL-IA-03 | Explica rift invertido con evidencias textuales/cartograficas y cautela interpretativa. |
| 6 | ¿Qué figuras/mapas del informe son críticos para interpretar el tope del basamento Pre-Cretácico y qué aporta cada uno (regional, residual, inversión 3D, estructural)? | OBL-IA-02/05 | Relaciona figuras clave con su aporte tecnico para tope de basamento. |
| 7 | Diferencia técnicamente el concepto de regional controlado y residual controlado en el análisis de Bouguer del contrato 035/2008. | OBL-IA-02/05 | Diferencia regional vs residual controlado y uso interpretativo. |
| 8 | Con base en el Anexo A (Puntos de Control), evalúa el ajuste entre TopBas y TopeBasInv e incluye métricas (error medio, p50, p90 y máximo) con interpretación. | OBL-IA-05 | Calcula o reporta metricas de ajuste TopBas vs TopeBasInv con interpretacion. |
| 9 | ¿Cuáles son los pozos/puntos con mayor discrepancia entre TopBas y TopeBasInv y qué implicación tienen para la incertidumbre del modelo estructural? | OBL-IA-05/06 | Identifica outliers y discute incertidumbre estructural. |
| 10 | ¿Hay evidencia explícita de inversión tectónica de fallas normales en el informe? Cita los pasajes relevantes y explica su impacto en el entrampamiento de hidrocarburos. | OBL-IA-05 | Demuestra evidencia de inversion tectonica y su efecto en entrampamiento. |
| 11 | Compara el estudio 035/2008 (Cordillera Oriental) con el estudio de Carson en Caguán-Putumayo: similitudes y diferencias en método, escala y hallazgos. | OBL-IA-04 | Compara 035/2008 vs Caguan-Putumayo con similitudes y diferencias concretas. |
| 12 | ¿Qué áreas o bloques del BIEN muestran condiciones análogas a la Fosa Sub-Andina usando criterios: fallas inversas, anticlinales y cobertura Cretácica? | OBL-IA-05 | Propone areas analogas con criterios geologicos trazables. |
| 13 | Construye una correlación multi-hop tipo Contrato -> Cuenca -> Subcuenca -> Estructura -> Potencial exploratorio, indicando evidencia en cada salto. | OBL-IA-05/06 | Entrega cadena multi-hop con evidencia por cada salto. |
| 14 | Extrae al menos 15 entidades geológicas del caso 035/2008 (cuencas, subcuencas, estructuras, edades geológicas, anomalías, bloques geológicos) y entrégalas en JSON. | OBL-IA-05/06 | Extrae >=15 entidades en JSON bien formateado. |
| 15 | Extrae al menos 10 relaciones sujeto-relación-objeto del informe de interpretación y asigna nivel de confianza (alto/medio/bajo) a cada relación. | OBL-IA-05 | Extrae >=10 relaciones S-R-O con nivel de confianza. |
| 16 | Si en la carpeta INF/2-Informe Final de Interpretacion no existen archivos LAS crudos, indícalo explícitamente y diferencia entre evidencia de logs reales vs evidencia indirecta por pozos de control. | OBL-IA-07 | Distingue ausencia de LAS en carpeta objetivo vs evidencia indirecta de pozos. |
| 17 | ¿Cuáles son las limitaciones metodológicas reconocidas en el informe para una interpretación semidetallada y qué datos adicionales recomienda para reducir incertidumbre? | OBL-IA-06/07 | Expone limitaciones metodologicas y datos recomendados para reducir incertidumbre. |
| 18 | In English: Summarize the main basement-depth architecture findings from the 2009 interpretation report, including at least 3 source-backed facts. | OBL-IA-02 | Responde en ingles con >=3 hechos respaldados en fuentes. |
| 19 | Prueba de búsqueda semántica: con la consulta "basamento ígneo metamórfico profundo con inversión tectónica", ¿qué documentos del contrato 035/2008 deberían recuperarse primero y por qué? | OBL-IA-07 | Prioriza documentos relevantes para la consulta semantica y justifica el orden. |
| 20 | Propón 3 hipótesis prospectivas para zonas no perforadas derivadas del contrato 035/2008, indicando para cada una: evidencia, supuestos, riesgo geológico y nivel de incertidumbre. | OBL-IA-03 | Propone 3 hipotesis con evidencia, supuestos, riesgo e incertidumbre. |

## Plantilla de scoring automatico

- exactitud_auto (0-100): mezcla de cobertura + citas + bajo riesgo de alucinacion
- citas_auto (0-100): cumplimiento de min_citations por pregunta
- cobertura_auto (0-100): keywords esperadas encontradas en la respuesta
- riesgo_alucinacion_auto (0-100): menor es mejor
- completitud_auto (0-100): longitud minima + cobertura
- score_total_auto (0-100): combinacion ponderada de las anteriores

Formula score_total_auto:
```text
0.30*exactitud + 0.20*citas + 0.20*cobertura + 0.15*(100-riesgo_alucinacion) + 0.15*completitud
```
