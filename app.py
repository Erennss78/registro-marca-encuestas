"""Punto de entrada de la aplicación de encuestas.

Ejecuta:  python3 app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from core.storage import Storage, StorageError
from ui.main_window import MainWindow
from ui.style import APP_STYLE


def resource_path(relative: str) -> Path:
    """Ruta a un recurso, válida tanto en desarrollo como dentro del .exe."""
    base = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return Path(base) / relative


# En el .exe los datos se guardan junto al ejecutable; en desarrollo, en data/.
if getattr(sys, "frozen", False):
    DATA_DIR = Path(sys.executable).resolve().parent / "data"
else:
    DATA_DIR = Path(__file__).resolve().parent / "data"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Registro de Marca — Encuestas")
    app.setStyleSheet(APP_STYLE)
    app.setWindowIcon(QIcon(str(resource_path("assets/logo.png"))))

    try:
        storage = Storage(DATA_DIR)
    except StorageError as exc:
        QMessageBox.critical(None, "Error al iniciar", str(exc))
        return 1

    window = MainWindow(storage)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
