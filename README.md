# GSB

Proyecto en relación con Old School RuneScape para recopilar datos históricos y analizarlos mediante reglas de asociación, con el fin de explorar relaciones entre los objetos del juego y las subidas y bajadas de sus precios.

## Documentación

- [Preparación de datos](Docs/preparacion_datos.md): fuente, agregación diaria, tratamiento de datos ausentes y diseño inicial de las transacciones.
- [Decisión de universo y umbrales](Docs/decision_universo_y_umbral.md): criterios y evidencia exploratoria para seleccionar objetos y etiquetar movimientos diarios.

## Entorno de notebooks

Crear el entorno local e instalar las dependencias desde la raíz del repositorio:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

En VS Code, seleccionar `.venv\Scripts\python.exe` como intérprete y kernel de los notebooks. `.venv/` está excluido de Git.
