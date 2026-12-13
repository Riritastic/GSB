# Decisión inicial: universo de objetos y umbrales de movimiento

Este documento registra la decisión inicial para construir las transacciones del proyecto Glienor. Se basa en una exploración de la tabla diaria procesada; el Notebook 03 debe reproducir estos resultados y permitir ajustar la decisión si sus gráficos o validaciones revelan algo distinto.

## Objetivo

Encontrar reglas de asociación interpretables entre movimientos diarios de precios de objetos comerciables de OSRS. El análisis debe evitar que objetos con muy pocas operaciones generen cambios ruidosos y debe producir suficientes transacciones para comparar reglas con soporte, confianza y lift. Las reglas describen co-movimientos históricos, no causalidad ni predicciones.

## Datos considerados

- Fuente analítica: `Data/Processed/daily/`, derivada de los Parquet originales.
- Cobertura de esta versión procesada: **2021-03-08 a 2026-10-17**. Para analizar variaciones se excluyen los días de mercado con cobertura bajo el umbral vigente, incluido el último día parcial.
- 8.235.725 filas objeto-día y 4.539 objetos en la tabla diaria.
- La variación `variacion_pct` exige precio observado en días consecutivos, mismo conjunto de lados de mercado y un día de mercado completo. Se excluyen valores imputados.
- Exploración que fundamenta esta decisión: **2026-12-13**, sobre los Parquet diarios vigentes en el repositorio.

## Decisión para el universo

Se usará un universo principal de **400 objetos**, definido así:

1. `tradeable = true`.
2. Fracción de días observados `frac_obs >= 0.90`, calculada sobre la grilla propia del objeto, desde su primera observación hasta el final del período.
3. Al menos una variación diaria válida.
4. Orden descendente por mediana del valor diario negociado (`gp_mediano`); seleccionar los primeros 400.

### Evidencia para elegir 400

Hay 3.878 objetos comerciables que cumplen `frac_obs >= 0.90` y tienen alguna variación válida. La tabla siguiente muestra cuánto cae la liquidez mínima al ampliar el universo:

| Tamaño del universo | `gp_mediano` mínimo (GP/día) | Mediana de fracción de días observados con ambos lados |
|---:|---:|---:|
| 100 | 10.696.486.149 | 1,000 |
| 200 | 3.178.364.842 | 1,000 |
| 300 | 1.647.327.047 | 1,000 |
| **400** | **975.729.974** | **1,000** |
| 600 | 372.913.612 | 1,000 |
| 800 | 155.603.911 | 1,000 |

Para los primeros 400, el percentil 10 de la fracción de días con ambos lados también es 1,000 al redondear a tres decimales y la mediana es 2.049 días con variación válida. En conjunto, 400 conserva una actividad alta y ofrece más variedad de objetos que un universo de 100 o 200. Se usará **200 objetos como sensibilidad** para comprobar que las reglas importantes no dependan únicamente del tamaño elegido.

## Decisión para etiquetar movimientos

La variación es el cambio porcentual diario del precio de referencia. Se compararán estas dos configuraciones, sobre las **690.922 variaciones válidas de 400 objetos y 2.024 días** observables:

- **A — umbral fijo absoluto:** `sube` si `variacion_pct >= +3%`; `baja` si `variacion_pct <= -3%`.
- **B — umbral propio del objeto:** `sube` si supera el percentil 90 del objeto y `baja` si cae bajo su percentil 10; en ambos casos el movimiento debe ser al menos `0,5%` en valor absoluto (`MIN_ABS = 0.5`).

La configuración A tiene una interpretación uniforme para todos los objetos. La B permite que objetos con distinta volatilidad tengan una frecuencia de etiquetas más comparable, sin aceptar movimientos diminutos como señal.

### Evidencia de densidad de etiquetas

La tabla muestra el promedio de objetos etiquetados por día, la proporción de observaciones objeto-día etiquetadas y la mediana de la prevalencia individual de una etiqueta direccional (`objeto:sube` o `objeto:baja`) entre las variaciones válidas. Esta última **no** es el soporte de una regla; ese soporte se calcula posteriormente sobre las transacciones.

| Método | Parámetro | Etiquetas/día, promedio | Objeto-día etiquetados | Prevalencia mediana por etiqueta |
|---|---:|---:|---:|---:|
| Fijo absoluto | ±1% | 152,40 | 44,64% | 24,88% |
| Fijo absoluto | ±2% | 76,68 | 22,46% | 11,91% |
| **Fijo absoluto (A)** | **±3%** | **42,48** | **12,45%** | **6,02%** |
| Fijo absoluto | ±5% | 15,85 | 4,64% | 1,88% |
| Cuantiles por objeto | Q90/Q10, mínimo ±0,5% (B) | 65,95 | 19,32% | 10,03% |

±1% genera demasiadas etiquetas para una cesta diaria; ±5% deja etiquetas con prevalencia mediana inferior al soporte mínimo que se quiere explorar. ±3% ofrece una densidad intermedia, mientras que Q90/Q10 crea una alternativa adaptada a cada objeto. También se exploró Q80/Q20 con mínimo ±0,5%; produjo 128,60 etiquetas por día en promedio, por lo que se descarta como demasiado densa para la comparación principal.

## Movimiento absoluto frente a relativo al mercado

El Notebook 03 calculará también variaciones relativas a la mediana diaria del universo como análisis de sensibilidad. En la exploración actual, esa mediana del mercado explica **0,66%** de la varianza de las variaciones (`R² = 0.0066`). Los conteos de etiquetas resultaron casi iguales para umbrales absolutos y relativos. Por ello, la decisión principal será usar variaciones **absolutas**; la versión relativa se conservará como comprobación, no como configuración central.

## Parámetros para el experimento de reglas

El Notebook 04 comparará A y B usando, para cada configuración:

- Soporte mínimo: **0,02 y 0,05**.
- Confianza mínima: **0,50 y 0,60**.
- Filtro orientativo: **lift ≥ 1,2**.

La elección final no se hará por una sola métrica: se revisarán soporte, confianza, lift, número de reglas, prevalencia de los elementos y estabilidad temporal. La mayor parte de las reglas debe tener respaldo suficiente y ser comprensible para el público de la aplicación.

## Estado de validación

Los Notebooks 03 y 04 se ejecutaron con el entorno `.venv` el 2026-12-13 y guardaron sus salidas. El Notebook 03 reprodujo las cifras exploratorias y generó `Data/Processed/universo_objetos.csv` y `Data/Processed/config_transacciones.json`. El Notebook 04 comparó A/B con dos ajustes de soporte y confianza; generó transacciones, `comparacion_configuraciones.csv` y `reglas_elegidas.csv`.

La configuración final elegida por el equipo es **A, S2 (amplio)**: soporte mínimo 0,02 y confianza mínima 0,50, con umbral de movimiento fijo de ±3 %. Produce **166 reglas**, frente a 1.188 de B/S2. Su soporte mediano es 2,62 %, confianza mediana 0,678 y lift mediano 11,25; para el top 50 de reglas aprendidas en entrenamiento, 100 % conserva lift > 1 en el período de test y el lift mediano en test es 27,84.

La decisión prioriza que el conjunto de reglas sea más manejable y comunicable: B/S2 eleva la confianza mediana (0,833), pero multiplica el número de reglas por más de siete y tiene lift mediano menor (8,40). Se acepta la menor confianza mediana de A/S2 como un tradeoff explícito, respaldado por mayor soporte y lift medianos y estabilidad temporal observada. Antes de presentar resultados se revisarán ejemplos y redundancias; por ejemplo, varias reglas relacionan partes de un mismo conjunto de equipo. Las reglas describen co-movimientos históricos, no causalidad.

La permutación independiente de etiquetas se ejecutó una vez por combinación y no produjo reglas en ninguna. Esto es una comprobación exploratoria, no una prueba estadística definitiva. La validación temporal también considera solo las 50 reglas principales de entrenamiento y usa lift > 1; se debe presentar con ese alcance y no generalizarla a todas las reglas.
