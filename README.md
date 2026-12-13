# GSB

Proyecto en relación con Old School RuneScape para recopilar datos históricos y analizarlos mediante reglas de asociación, con el fin de explorar relaciones entre los objetos del juego y las subidas y bajadas de sus precios.

## Documentación

- [Preparación de datos](Docs/preparacion_datos.md): fuente, agregación diaria, tratamiento de datos ausentes y diseño inicial de las transacciones.
- [Decisión de universo y umbrales](Docs/decision_universo_y_umbral.md): criterios y evidencia exploratoria para seleccionar objetos y etiquetar movimientos diarios.
- [Guía para reproducir resultados](Docs/reproducir_resultados.md): entorno, orden de ejecución, artefactos y criterios de interpretación.
- [Reproducción de resultados](Docs/reproducir_resultados.md): entorno, orden de ejecución, artefactos y cautelas del experimento.

## Resultados actuales

El análisis usa 400 objetos comerciables y compara dos representaciones de movimientos diarios: cambios absolutos de ±3 % (A) y cuantiles por objeto con mínimo absoluto de ±0,5 % (B). El Notebook 04 produjo 7–1.188 reglas según configuración; la selección automática actual genera 1.188 reglas para B con soporte 0,02 y confianza 0,50. Esta sugerencia requiere revisión de interpretabilidad y redundancia antes de considerarse definitiva.

## Entorno de notebooks

Crear el entorno local e instalar las dependencias desde la raíz del repositorio:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python -m pip check
```

En VS Code, seleccionar `.venv\Scripts\python.exe` como intérprete y kernel de los notebooks. `.venv/` está excluido de Git. `requirements.txt` describe las dependencias directas; `requirements-lock.txt` registra las versiones usadas para reproducir los resultados actuales.

## Resultados principales

Se procesaron 8.235.725 filas objeto-día para 4.539 objetos, entre 2021-03-08 y 2026-10-17. El experimento compara movimientos A (±3 %) y B (cuantiles por objeto Q90/Q10, mínimo ±0,5 %). La sugerencia automática actual es B con soporte 0,02 y confianza 0,50, que produce 1.188 reglas; su interpretabilidad y el tamaño de la lista aún deben revisarse antes de declarar una selección final. La [guía de reproducción](Docs/reproducir_resultados.md) contiene la tabla comparativa y las cautelas metodológicas.
