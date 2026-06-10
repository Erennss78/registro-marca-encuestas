#!/bin/bash
# Doble clic para abrir la aplicación de encuestas.
# Se sitúa en la carpeta del programa y lo ejecuta con Python 3.
cd "$(dirname "$0")" || exit 1
python3 app.py
