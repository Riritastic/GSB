# GSB

Proyecto en relación con Old School RuneScape para recopilar datos históricos y analizarlos mediante reglas de asociación, con el fin de explorar relaciones entre los objetos del juego y las subidas y bajadas de sus precios.

## Documentación

- [Preparación de datos](Docs/preparacion_datos.md): fuente, agregación diaria, tratamiento de datos ausentes y diseño inicial de las transacciones.
- [Decisión de universo y umbrales](Docs/decision_universo_y_umbral.md): criterios y evidencia exploratoria para seleccionar objetos y etiquetar movimientos diarios.
- [Guía para reproducir resultados](Docs/reproducir_resultados.md): entorno, orden de ejecución, artefactos y criterios de interpretación.

## Resultados actuales

El análisis usa 400 objetos comerciables. Se eligió A/S2 (cambios absolutos de ±3 %, soporte 0,02, confianza 0,50): 166 reglas, soporte mediano 2,62 %, confianza mediana 0,678 y lift mediano 11,25. La selección prioriza un conjunto más manejable que las 1.188 reglas de B/S2; sus reglas siguen sujetas a revisión de redundancia y se interpretan como co-movimientos, no causalidad.

## Entorno de notebooks

Crear el entorno local e instalar las dependencias desde la raíz del repositorio:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python -m pip check
```

En VS Code, seleccionar `.venv\Scripts\python.exe` como intérprete y kernel de los notebooks. `.venv/` está excluido de Git. `requirements.txt` describe las dependencias directas; `requirements-lock.txt` registra las versiones usadas para reproducir los resultados actuales.
