# Instrucciones del proyecto (para Claude Code)

App de escritorio en **Python + PySide6** para digitalizar y analizar encuestas.
Sirve para: crear encuestas a mano, **contar respuestas** de papel con botones
(tipo contador), **importar encuestas desde Excel** (Microsoft Forms) que se
analizan automáticamente, y ver **resultados y gráficos**.

## Objetivo principal de este repo

El usuario está en **Windows** y quiere un **ejecutable `.exe`** para abrir la
app con doble clic, sin usar la terminal.

### Cómo compilar el .exe en Windows (forma fácil)

Doble clic en **`build_windows.bat`**. Hace todo solo: crea un entorno aislado,
instala dependencias y genera el ejecutable en `dist\`.

### Cómo compilar manualmente (si lo prefieres paso a paso)

```bat
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt pyinstaller
python build.py
```

El resultado queda en **`dist\Encuestas Registro de Marca.exe`**.

> Nota: al abrir el .exe por primera vez, Windows puede mostrar una advertencia
> de "editor desconocido" (SmartScreen). Es normal en apps no firmadas: pulsa
> **"Más información" → "Ejecutar de todas formas"**.

## Probar sin compilar

```bat
py -3 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

## Estructura del código

- `app.py` — punto de entrada (crea la ventana).
- `core/` — lógica pura (sin interfaz):
  - `models.py` — modelos de datos (encuesta, pregunta, conteo).
  - `storage.py` — guardado/carga en `data/store.json`.
  - `analysis.py` — conteos y porcentajes por pregunta.
  - `excel_import.py` — importación automática desde Excel de MS Forms.
  - `excel_io.py` — exportar resultados a Excel.
- `ui/` — interfaz (PySide6), una vista por pestaña.
- `assets/` — logo e ícono (`logo.png`, `app.ico`).

## Datos del usuario

Se guardan en `data/store.json` (junto al .exe al compilar, o en la carpeta del
proyecto en desarrollo). La carpeta `data/` está en `.gitignore`: **no se sube**.
Hay respaldo/recuperación dentro de la app (pestaña «Importar de Excel»).
