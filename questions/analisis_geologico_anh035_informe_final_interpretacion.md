# Analisis geologico integrado

## Proyecto analizado
- Contrato: `ANH-035-2008`
- Informe base: `INF/2-Informe Final de Interpretacion/2009-05-01_ANH-035. INFORME FINAL DE INTERPRETACION [2009]_263248849.pdf`
- Figuras usadas: `INF/0352335/CORDILLERA/Interpretacion/Figura1-20` y `profile 1-6`
- Enfoque: interpretacion estructural de basamento Pre-Cretacico por gravimetria + magnetometria + control de pozos/sismica.

## Nota sobre datos LAS
En la carpeta solicitada (`INF/2-Informe Final de Interpretacion`) no se encontraron archivos `.las`, `.lis` o `.dlis`.
Por tanto, este analisis de "pozos/LAS" se basa en:
- pozos de control del Anexo A,
- perfiles de modelado gravimetrico-magnetico (Figuras 13-18),
- y mapas estructurales del tope de basamento.

## Lectura tecnica de imagenes

### 1) Anomalia de Bouguer e IMTRP (Figuras 3C y 4B)
- Se observa una faja NE-SW de anomalias fuertes que coincide con el corredor estructural regional (Bogota - Tunja - Villavicencio - Yopal).
- El patron magnetico (IMTRP) replica en gran parte los gradientes principales de Bouguer, pero con mayor contenido de alta frecuencia (mas detalles locales/fallas).
- La convergencia Bouguer + magnetica sugiere contraste de densidad/susceptibilidad robusto para delimitar altos y bajos de basamento.

### 2) Separacion regional-residual controlada (Figuras 9 y 10)
- El regional controlado (Fig. 9) define arquitectura profunda de gran longitud de onda.
- El residual controlado (Fig. 10) realza estructuras de interes exploratorio (gradientes y cierres).
- Coherente con el texto del informe: anomalias residuales tipicas entre -1 y -10 mGal para objetivos semidetallados.

### 3) Tope de basamento (Figuras 11 y 12)
- La inversion 3D (Fig. 11) y el mapa estructural (Fig. 12) muestran compartimentacion tectonica marcada.
- Se confirma un eje profundo tipo rift/inversion en tendencia general NE-SW (Bloque Muisca), con cambios bruscos laterales.
- Contornos estructurales indican zonas muy profundas (valores negativos altos) y altos de basamento someros hacia flancos y bloques elevados.

### 4) Euler (Figuras 19 y 20)
- Las soluciones Euler profundas se concentran en lineamientos preferentes, no aleatorios.
- Las familias de lineamientos principales son compatibles con fallamiento invertido y zonas de transferencia que segmentan la cuenca.
- Las zonas con mayor densidad de soluciones profundas coinciden con bordes estructurales mayores interpretados en Fig. 12.

### 5) Perfiles 1-6 (Figuras 13-18)
- Ajuste observado vs calculado es bueno en gravedad y aceptable-bueno en magnetica.
- Los modelos soportan fallas inversas de bajo a medio angulo, con repeticion estratigrafica local y potencial de cierres anticlinales.
- Parametros de modelado reportados:
  - Basamento: densidad aprox. 2.70-2.75 g/cc
  - Secuencias Cretacico-Terciarias: aprox. 2.30-2.65 g/cc

## Analisis de tablas (Anexo A: Puntos de Control)

### Estadistica general
- Registros parseados: **296**
- Controles con `TopBas > 0`: **238**
- Registros con `TopBas = 0`: **57** (puntos de apoyo/no-pozo o condiciones de afloramiento)
- `TopBas < 0`: **1** (caso puntual de referencia altimetrica)

### Calidad de ajuste TopBas vs TopeBasInv
Error evaluado como: `TopBas + TopeBasInv` (deberia tender a 0 en buen ajuste)

- Controles `TopBas > 0` (n=238):
  - Error absoluto medio: **7.09 m**
  - P50: **1.76 m**
  - P90: **14.18 m**
  - Maximo: **170.69 m**

- Subconjunto de pozos "reales" (heuristico, n=195):
  - Error absoluto medio: **4.79 m**
  - P50: **1.35 m**
  - P90: **11.84 m**
  - Maximo: **87.87 m**

Interpretacion: el ajuste es globalmente bueno para escala regional-semidetallada; los mayores residuos aparecen en pocos puntos de control profundos/sinteticos.

### Ejemplos de control por pozo
- `Las_Pavas-1`: TopBas 2704.80 m vs Inv -2704.68 m (error 0.12 m)
- `Las_Pavas-2`: 2764.23 vs -2770.98 (error -6.75 m)
- `Velasquez-1`: 2406.70 vs -2410.45 (error -3.75 m)
- `RIO_VERDE-1`: 3587.00 vs -3586.82 (error 0.18 m)
- `TRINIDAD-1`: 3290.00 vs -3290.05 (error -0.05 m)
- `ARIMENA-1`: 1820.57 vs -1820.50 (error 0.07 m)
- `COPORO-1`: 6600.00 vs -6597.59 (error 2.41 m)
- `CONDOR-1`: 6700.00 vs -6695.00 (error 5.00 m)

Outliers relevantes:
- `TNS-1`: 3400.00 vs -3570.69 (error -170.69 m)
- `A-2`: 7700.00 vs -7606.37 (error 93.63 m)

## Interpretacion geologica integrada
- El modelo estructural sustenta tres dominios/sub-cuencas en la zona (Valle Medio del Magdalena, Muisca y Surco Sub-Andino), con fuerte sobreimpresion tectonica terciaria tardia.
- La sub-cuenca Muisca aparece como dominio profundo y segmentado; la inversion tectonica reactivo fallas normales y genero compartimentacion.
- Hacia el piedemonte y foreland sub-andino se reconocen gradientes estructurales favorables para trampas combinadas (estructurales + estratigraficas).
- Los altos de basamento y bordes de bloques son objetivos prioritarios para maduracion/prospeccion, especialmente donde coinciden:
  - gradiente gravimetrico,
  - lineamiento magnetico,
  - y control de pozo/sismica 2D.

## Implicaciones exploratorias
- Objetivos de mayor interes:
  - altos estructurales de basamento con cobertura Cretacica-Terciaria,
  - zonas de inversion y transferencias,
  - cierres anticlinales sobre fallas inversas de bajo-mediano angulo.
- Riesgo principal: heterogeneidad lateral alta y cambios abruptos de espesor/relieve de basamento.
- Recomendacion tecnica: refinar con nuevos controles de pozo y/o sismica local en zonas de mayor gradiente residual antes de ubicar pozos exploratorios.

## Limitaciones del presente analisis
- No se interpretaron curvas petrofisicas LAS crudas de la carpeta indicada porque no existen alli.
- El estudio es de potenciales (grav/mag) y define macro-arquitectura estructural; no reemplaza interpretacion petrofisica detallada de reservorio.
