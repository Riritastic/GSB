# Reproducir los resultados de Glienor

Esta guía describe cómo reconstruir el análisis y el experimento de reglas de asociación. La pauta vigente establece una entrega final centrada en análisis exploratorio y comparación experimental; la aplicación web es opcional. El repositorio debe incluir notebooks, instrucciones de ejecución y los principales resultados. Ver [`Proyecto semestral.pdf`](Proyecto%20semestral.pdf).

## 1. Entorno

La ejecución registrada usó Python 3.14 y las versiones exactas guardadas en `requirements-lock.txt`. Desde la raíz del repositorio, en PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python -m pip check
```

En VS Code, seleccionar `.venv\Scripts\python.exe` como intérprete y kernel. Abrir cada notebook desde `Notebooks/` para que sus rutas relativas se resuelvan correctamente. Para reproducir una corrida completa, usar **Restart Kernel** y ejecutar las celdas en orden; guardar el notebook con **Ctrl+S** al terminar.

## 2. Datos

Los Parquet originales no se versionan en Git. Su origen, licencia y ruta de descarga están documentados en [`Data/Raw/README.md`](../Data/Raw/README.md); corresponden a la versión 1 del [dataset de Kaggle OSRS Grand Exchange 5m](https://www.kaggle.com/datasets/antonygarand/osrs-ge-5m). La copia local esperada es:

```text
Data/Raw/
  items.parquet
  prices_5m/year=YYYY/month=MM/data.parquet
```

Para repetir el análisis desde la salida procesada, no hace falta descargar Raw: los Parquet diarios están versionados en `Data/Processed/daily/`. Esta versión cubre 2021-03-08 a 2026-10-17, con **68 particiones, 8.235.725 filas objeto-día y 4.539 objetos**.

## 3. Orden de ejecución

Ejecutar los notebooks desde `Notebooks/` y con el kernel `.venv`:

1. **`01_obtencion_y_cobertura.ipynb`** — inventaría los 68 meses, verifica tipos y cobertura, y confirma la unidad temporal. El `timestamp` es un índice de intervalos de cinco minutos; los segundos Unix se obtienen con `timestamp × 300`. Para la revisión completa, `YEARS = None`.
2. **`02_agregacion_diaria.ipynb`** — agrega precios por objeto/día UTC, calcula métricas y produce particiones `Data/Processed/daily/anio=YYYY/mes=MM/`. Usa un límite de 3 GB de memoria, cuatro hilos y temporales en `.duckdb_tmp`. Si la salida existente coincide en número de filas, objetos y rango de fechas, la conserva sin sobrescribir. Si la transformación produce otro resumen, detiene el proceso y pide configurar una ruta `GSB_PROCESSED` nueva; no elimina la salida anterior.
3. **`03_eda_variaciones.ipynb`** — lee la tabla diaria, selecciona el universo y fija etiquetas A/B. Genera `universo_objetos.csv` y `config_transacciones.json`.
4. **`04_reglas_asociacion.ipynb`** — usa la configuración anterior, construye transacciones y compara FP-Growth con dos umbrales de soporte/confianza. Genera los artefactos de comparación y las reglas.

Para reproducir solo la comparación final desde una clonación del repositorio, basta con ejecutar los notebooks **03 y 04**, porque la tabla diaria ya está incluida. Para reconstruir también el procesamiento, descargar el dataset original y ejecutar 01 y 02 antes de 03 y 04.

## 4. Archivos generados

Los notebooks 03 y 04 escriben los resultados pequeños y reutilizables bajo `Data/Processed/`:

- `config_transacciones.json` y `universo_objetos.csv`.
- `transactions/transactions_daily_A.parquet` y `transactions_daily_B.parquet`.
- `comparacion_configuraciones.csv` y `reglas_elegidas.csv`.

Los notebooks también guardan salidas concisas —tablas y gráficos— para mostrar los resultados de la ejecución. No guardar dumps completos de millones de filas. Los archivos de trabajo de DuckDB (`Data/Processed/.duckdb_tmp/`) son temporales y no deben incluirse en Git.

## 5. Resultado actual y cómo interpretarlo

La configuración vigente compara:

- **A:** cambios absolutos de ±3 %.
- **B:** cuantiles Q90/Q10 por objeto, con movimiento mínimo absoluto de ±0,5 %.
- **Universo:** 400 objetos comerciantes con `frac_obs ≥ 0,90`, seleccionados por valor mediano diario negociado.
- **Experimento:** soportes mínimos 0,05/0,02, confianzas mínimas 0,60/0,50, lift mínimo 1,2; semilla aleatoria 42 y corte temporal 70/30.

Resultados de la corrida guardada:

| Configuración | Reglas | Soporte mediano | Confianza mediana | Lift mediano | Top 50 de entrenamiento con lift > 1 en test |
|---|---:|---:|---:|---:|---:|
| A, estricta (0,05/0,60) | 7 | 5,93 % | 0,737 | 7,79 | 100 % |
| A, amplia (0,02/0,50) | 166 | 2,62 % | 0,678 | 11,25 | 100 % |
| B, estricta (0,05/0,60) | 101 | 6,27 % | 0,719 | 7,39 | 100 % |
| B, amplia (0,02/0,50) | 1.188 | 2,32 % | 0,833 | 8,40 | 100 % |

La selección final del equipo es **A amplia (S2)**: 166 reglas, soporte mediano 2,62 %, confianza mediana 0,678 y lift mediano 11,25. Se prefiere a B/S2, que genera 1.188 reglas, aunque B/S2 obtiene mayor confianza mediana (0,833). La decisión prioriza un conjunto más manejable, con mayor soporte y lift medianos en esta corrida; la menor confianza de A/S2 es un tradeoff que debe explicarse.

Como ejemplos del archivo final: `Primordial crystal:sube → Primordial boots:sube` (soporte 2,32 %, confianza 0,887, lift 30,95; 47 días) y `Armadyl chestplate:baja → Armadyl chainskirt:baja` (2,22 %, 0,849, 26,85; 45 días). Son relaciones entre objetos relacionados y no demuestran causalidad. En la comparación, ninguna permutación aleatoria produjo reglas, pero solo se ejecutó una por combinación. La validación temporal muestra lift > 1 para el top 50 de entrenamiento, no para todas las reglas. Presentar ambas comprobaciones con ese alcance.

## 6. Criterios para guardar y entregar

- Guardar los notebooks después de una ejecución desde kernel reiniciado, con las salidas finales concisas.
- Conservar los Parquet diarios, la configuración, las transacciones, la comparación y las reglas para que los resultados se puedan inspeccionar sin volver a cargar millones de filas.
- Mantener Raw fuera de Git y conservar sus instrucciones de descarga y atribución.
- El README raíz debe resumir el problema, los datos y los resultados principales; el video de entrega tiene un máximo de tres minutos según la pauta vigente.
