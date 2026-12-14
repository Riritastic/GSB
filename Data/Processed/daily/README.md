# Datos diarios procesados

Esta carpeta contiene la agregación diaria derivada de los Parquet originales de `Data/Raw/`.

- Fuente: particiones mensuales de `Data/Raw/prices_5m/` y catálogo `Data/Raw/items.parquet`.
- Atribución y licencia de la fuente: OSRS Wiki / Weird Gloop contributors, distribuido por [Antony Garand en Kaggle](https://www.kaggle.com/datasets/antonygarand/osrs-ge-5m), CC BY-NC-SA 3.0. Ver [`Data/Raw/README.md`](../../Raw/README.md) para procedencia y atribución completas.
- Granularidad: una fila por objeto (`itemId`) y día UTC.
- Salida prevista: archivos Parquet particionados por año y mes (`anio=YYYY/mes=MM/`).
- Generación: notebook `Notebooks/02_agregacion_diaria.ipynb`, usando las funciones compartidas de `Notebooks/gsb_comun.py`.

Los datos originales no se modifican. Esta carpeta se reserva para esta variante diaria; otras transformaciones futuras pueden vivir en carpetas hermanas de `Data/Processed/`.

**Estado de esta salida:** 68 particiones mensuales, 8.235.725 filas objeto-día y 4.539 objetos, desde 2021-03-08 hasta 2026-10-17. Se verificó que no hay duplicados por `itemId` y fecha, que las fechas corresponden a sus particiones y que las variaciones no usan precios imputados. Documentar aquí cualquier cambio al regenerar los archivos.
