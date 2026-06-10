"""Compila la aplicación a un ejecutable con PyInstaller.

Funciona en Windows (genera un .exe) y también en macOS/Linux (para pruebas).
Genera un único archivo ejecutable en la carpeta `dist/`.

Uso:
    python build.py

Requisitos: las dependencias de requirements.txt y pyinstaller instalados.
(En Windows, lo más fácil es ejecutar `build_windows.bat`, que lo hace todo.)
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_NAME = "Encuestas Registro de Marca"


def main() -> int:
    icon = HERE / "assets" / "app.ico"
    logo = HERE / "assets" / "logo.png"
    add_data = f"{logo}{os.pathsep}assets"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",        # sin consola negra
        "--onefile",         # un solo .exe
        "--name",
        APP_NAME,
        "--icon",
        str(icon),
        "--add-data",
        add_data,
        str(HERE / "app.py"),
    ]
    print("Compilando con PyInstaller...\n", " ".join(cmd), "\n")
    result = subprocess.run(cmd, cwd=HERE)
    if result.returncode == 0:
        print("\n✅ Listo. El ejecutable está en:", HERE / "dist")
    else:
        print("\n❌ La compilación falló. Revisa los mensajes de arriba.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
