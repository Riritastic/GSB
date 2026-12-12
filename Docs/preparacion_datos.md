# Preparación de datos para Glienor

Este documento registra las decisiones iniciales para convertir el historial de precios del Grand Exchange de OSRS en datos diarios y en transacciones utilizables por el modelo de reglas de asociación. Las decisiones marcadas como **por validar** se deben confirmar mediante el análisis exploratorio antes de considerarlas definitivas.

## Fuente y alcance inicial

- Fuente propuesta: [OSRS Grand Exchange 5m price series (Kaggle)](https://www.kaggle.com/datasets/antonygarand/osrs-ge-5m).
- El conjunto contiene particiones Parquet mensuales de precios y un archivo `items.parquet` para relacionar `itemId` con el nombre y otros atributos del objeto.
- La colección completa es grande (aproximadamente 4.8 GB según la ficha del dataset). Se conservará como dato de origen; no es necesario cargarla completa para explorar.
- **Alcance analítico:** todas las particiones disponibles, de 2021 a 2026 (68 particiones mensuales: 10 en 2021, 12 en cada año de 2022 a 2025 y 10 en 2026). El equipo decidió ampliar el análisis a todos los años porque 2026 por sí solo aportaría solo unas 290 transacciones diarias. Como segunda configuración se podrá comparar contra una ventana reciente (p. ej. los últimos 1–2 años), por posibles cambios estructurales del juego (impuestos del GE, parches). Se verificó en el notebook 01 que 2026 cubre del 1 de enero al 17 de octubre; el 17 de octubre es un día parcial (la versión 1 del dataset se publicó ese día). El inicio de 2021 se verificará al ejecutar con todos los años.
- **Unidad del `timestamp` (verificada).** Contra lo que indica el README del dataset ("segundos Unix"), el campo `timestamp` de los Parquet es el **índice de bucket de 5 minutos**, es decir, segundos Unix ÷ 300 (valores de ~5,9 millones para 2026). Los segundos Unix reales son `timestamp × 300`. Se comprobó en el notebook 01 probando ambos factores contra el año y mes de cada partición: con ×300 las 10 particiones de 2026 caen dentro de su propio mes (la de enero parte exactamente en 2026-01-01 00:00 UTC), y con ×1 ninguna. El rango en 1970 que reporta el README corresponde a esos mismos valores leídos como segundos. Las fechas siempre se calculan en UTC.

### Almacenamiento sugerido

```text
Data/
  Raw/                             # colección original descargada, sin modificar
  Processed/daily/                 # tabla derivada por objeto y día
  Processed/transactions/          # entradas diarias para reglas de asociación
```

La colección original ya está disponible en `Data/Raw/`, incluyendo `items.parquet` y las particiones mensuales de precios. El contenido de `Data/Raw/` se ignora en Git, excepto su `README.md`, que conserva la procedencia, licencia y atribución. Los resultados procesados se guardarán en `Data/Processed/` y podrán incluirse en Git una vez generados y revisados.

## Esquema de entrada

La tabla `prices_5m` contiene observaciones de cinco minutos. Los campos analíticos esperados son:

| Campo | Significado |
|---|---|
| `itemId` | Identificador del objeto. |
| `timestamp` | Índice del intervalo de cinco minutos (segundos Unix ÷ 300); el inicio del intervalo en segundos Unix es `timestamp × 300`. |
| `avgHighPrice` | Precio promedio de operaciones de compra instantánea en el intervalo. |
| `highPriceVolume` | Unidades negociadas en el lado de compra instantánea. |
| `avgLowPrice` | Precio promedio de operaciones de venta instantánea en el intervalo. |
| `lowPriceVolume` | Unidades negociadas en el lado de venta instantánea. |

Los campos de precio pueden ser nulos cuando no hay operaciones de ese lado. Los tipos numéricos pueden variar entre particiones mensuales; el lector debe unificar los esquemas al leer varios Parquet. Las filas sin operaciones en ninguno de los lados pueden estar omitidas.

## Transformación a datos diarios

### 1. Validación y normalización

1. Leer las particiones del alcance (2021–2026) y solo las columnas necesarias, unificando los tipos entre meses (los precios son enteros o `double` según la partición).
2. Convertir `timestamp × 300` a fecha UTC (con la sesión de DuckDB en UTC, para que el corte de día no dependa de la zona horaria local) y ordenar por `itemId` y timestamp.
3. Unir `items.parquet` para conservar el nombre del objeto en las salidas legibles.
4. Revisar duplicados, timestamps faltantes, precios nulos o cero y consistencia entre precio y volumen.
5. Distinguir una ausencia esperada de operaciones de una posible interrupción o falta de datos en la fuente. Como las filas sin operaciones se omiten, esto solo es posible a nivel de mercado: un intervalo de 5 minutos sin filas para ningún objeto es un hueco de la fuente. Se calcula la cobertura diaria (288 intervalos por día) y se marca como incompleto el día bajo un umbral (provisional: 90 %).

### 2. Promedios diarios ponderados por volumen

Para cada objeto y fecha se agregan por separado las compras y las ventas instantáneas. Se pondera cada precio de cinco minutos por el volumen de ese mismo lado:

```text
precio_compra_dia = sum(avgHighPrice * highPriceVolume) / sum(highPriceVolume)
precio_venta_dia  = sum(avgLowPrice  * lowPriceVolume)  / sum(lowPriceVolume)
```

Cada promedio incluye únicamente intervalos con precio válido y volumen positivo. Para el cálculo ponderado, `volumen_compra_dia` y `volumen_venta_dia` serán la suma de los volúmenes de esos mismos intervalos válidos; así, precio y denominador siempre se refieren a las mismas observaciones. Si se desea conservar el volumen reportado total, se guardará aparte para poder detectar discrepancias entre precio y volumen. Un volumen cero se mantiene como cero: no se reemplaza por un volumen anterior.

### 3. Precio compuesto de referencia

Se conservarán los dos precios diarios anteriores y se calculará, cuando haya volumen válido, un precio compuesto:

```text
precio_ref_dia = (
    precio_compra_dia * volumen_compra_dia
  + precio_venta_dia  * volumen_venta_dia
) / (volumen_compra_dia + volumen_venta_dia)
```

Este campo es una **definición analítica del proyecto**, no una cotización oficial única. Si solo hay observaciones válidas en uno de los lados, se puede usar ese precio como referencia y marcar el registro como unilateral. Se conservarán indicadores que permitan saber qué lados contribuyeron al cálculo (`lados`: `ambos`, `solo_compra`, `solo_venta`). Cambiar de un día con ambos lados a uno unilateral desplaza el precio compuesto en torno a medio spread sin que haya un movimiento real, por lo que la variación diaria exige los mismos lados ambos días (ver abajo).

También se podrá calcular la diferencia relativa entre ambos lados cuando existan los dos precios:

```text
spread_pct = 100 * (precio_compra_dia - precio_venta_dia)
                  / ((precio_compra_dia + precio_venta_dia) / 2)
```

El spread y los volúmenes por lado se conservarán como variables descriptivas. Su uso como entradas de las reglas —o la creación de un índice adicional de balance de volumen— queda **por validar** en el análisis exploratorio; no se combinarán en un índice opaco sin justificarlo.

### 4. Precios ausentes y arrastre del último valor

Para preservar la continuidad de series o facilitar la visualización, se podrá arrastrar hacia adelante el último precio válido del **mismo objeto**. El arrastre será siempre hacia adelante en el tiempo; nunca se usarán valores futuros para rellenar fechas anteriores.

- El arrastre se aplica a campos de precio, no a volumen. En la implementación (notebook 02) se arrastra solo `precio_ref_dia` (`precio_ref_arrastrado`), con una vigencia máxima provisional de 30 días (`MAX_DIAS_ARRASTRE`).
- Se conservarán indicadores como `precio_imputado` y `dias_desde_observacion` (o equivalentes), para distinguir datos observados de valores arrastrados.
- Un precio cero se tratará como ausente solo si la inspección confirma que representa falta de observación. Precio cero con volumen positivo se marcará para revisión, no se corregirá automáticamente.
- Si no existe un valor anterior válido, el precio permanece nulo.
- **Importante para el modelo:** un precio arrastrado no representa una operación del día. No se usará por sí solo para etiquetar un objeto como estable ni para crear una entrada de asociación.

## Variables de movimiento y transacciones

El objetivo es estudiar co-movimientos de precio, no predecir un precio futuro. Como primera representación, se calculará el cambio porcentual del precio de referencia entre días consecutivos:

```text
variacion_pct(item, dia) = 100 * (precio_ref_dia / precio_ref_dia_anterior - 1)
```

La variación se calculará solo si ambos días tienen un precio de referencia observado y válido, con denominador positivo, y si el conjunto de lados que contribuyó es el mismo ambos días (`variacion_pct`). Para el análisis de sensibilidad se conserva también `variacion_pct_cualquier_lado`, sin la restricción de lados. Si falta un día o el precio fue arrastrado, la variación queda nula para el modelo; no se interpretará el cambio entre observaciones separadas como si fuera una variación de un solo día. Después de inspeccionar las distribuciones, se elegirán umbrales para crear etiquetas como `itemId:sube` y `itemId:baja`. La banda de estabilidad, si se incorpora, también debe definirse y justificarse. Los umbrales quedan **por validar**; no se fijan en este documento.

- Una transacción representa un día UTC.
- Sus elementos son las etiquetas de movimiento de objetos con observaciones válidas para el período comparado.
- Si un objeto no tuvo operaciones observables o su precio está imputado ese día, no se crea automáticamente una etiqueta de movimiento para él.
- Se evaluará un volumen mínimo por día para reducir señales basadas en muy pocas operaciones; el umbral se decidirá después de explorar los datos.
- Una regla como `{objeto A: sube} -> {objeto B: sube}` describe una asociación histórica. No implica causalidad ni garantiza que el movimiento se repita.

## Archivos derivados propuestos

1. **`Data/Processed/daily/`** (un archivo Parquet por año, `anio=YYYY/`, para mantener cada archivo bajo el límite de 100 MB de GitHub): formato largo, una fila por `itemId` y fecha, con una grilla continua de días desde la primera observación de cada objeto. Incluirá fecha, identificador/nombre, precios diarios por lado, volúmenes, precio compuesto, spread, variación porcentual e indicadores de observación/imputación.
2. **`Data/Processed/transactions/`**: formato largo, una fila por fecha y etiqueta (`date`, `itemId`, `token`), o una representación equivalente que permita reconstruir cada cesta diaria.

La tabla diaria será la salida reproducible de la transformación; la tabla de transacciones será la entrada específica al algoritmo de reglas. Al generar los archivos se documentarán la versión del dataset, los meses incluidos, los umbrales elegidos y las reglas de limpieza aplicadas.

## Decisiones pendientes para el análisis exploratorio

- Revisar la cobertura diaria efectiva de 2021–2026 (en 2026 ya verificada: 290 días sin ningún día faltante, 304 intervalos faltantes del mercado, 73 días bajo 288 intervalos y el 17 de octubre parcial con 55 %), el inicio parcial de 2021 y la existencia de huecos largos en años anteriores.
- Definir qué hacer con días incompletos y cuánto tiempo puede considerarse vigente un precio arrastrado.
- Seleccionar el criterio de precio de referencia y comprobar casos con solo un lado activo.
- Elegir el período de comparación, los umbrales de subida/bajada y el volumen mínimo.
- Comparar al menos dos configuraciones de soporte/confianza para las reglas, según la especificación del proyecto, y valorar soporte, confianza, lift, cantidad e interpretabilidad de las reglas.
