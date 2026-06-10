<p align="center">
  <img src="assets/logo.png" width="120" alt="Logo">
</p>

<h1 align="center">Encuestas — Registro de Marca</h1>

App de escritorio para **digitalizar y analizar encuestas**: crea encuestas a
mano, **cuenta respuestas de papel** con botones (tipo contador), **importa
encuestas desde Excel** (Microsoft Forms) que se analizan solas, y mira
**resultados y gráficos**.

## Windows: crear el ejecutable (.exe)

Doble clic en **`build_windows.bat`** → genera `dist\Encuestas Registro de Marca.exe`.

> Requiere [Python](https://www.python.org/downloads/) instalado (marca *"Add
> Python to PATH"*). Al abrir el .exe la primera vez, si Windows muestra
> "editor desconocido": **Más información → Ejecutar de todas formas**.

## Abrir sin compilar (cualquier sistema)

```bash
python -m pip install -r requirements.txt
python app.py
```

En macOS también puedes hacer doble clic en **`Abrir encuestas.command`**.

## Las 5 pestañas

1. **Mis encuestas** — crea encuestas y sus preguntas (opción única, opción
   múltiple, escala 1–N o texto). Sin tocar código.
2. **Importar de Excel** — carga un Excel de Microsoft Forms y la encuesta se
   crea **con su análisis listo**. Queda de solo lectura. Aquí también está el
   respaldo de seguridad de todos tus datos.
3. **Contar respuestas** — por cada opción hay un botón **＋**: lo presionas una
   vez por cada respuesta del papel, o escribes el total directo.
4. **Resultados** — tablas con conteos y porcentajes por pregunta; exporta a Excel.
5. **Gráficos** — barras o pastel por pregunta; se pueden guardar como imagen.

## ¿Dónde se guardan los datos?

En `data/store.json` (junto al ejecutable, o en esta carpeta en desarrollo).
Usa **Importar de Excel → Guardar respaldo** para una copia de seguridad.

## Dependencias

PySide6 (interfaz), pandas + openpyxl (Excel), matplotlib (gráficos). Ver
`requirements.txt`.
