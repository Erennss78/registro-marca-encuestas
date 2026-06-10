"""Pestaña 'Importar de Excel': crea encuestas con su análisis desde un Excel.

Al cargar un archivo de Microsoft Forms, detecta las preguntas y tabula los
conteos automáticamente. La encuesta importada queda de solo lectura y aparece
en «Resultados» y «Gráficos». También gestiona el respaldo de todos los datos.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.excel_import import import_survey_from_excel
from core.storage import Storage, StorageError


class ExcelView(QWidget):
    """Importación automática de encuestas desde Excel y respaldo de datos."""

    def __init__(self, storage: Storage, on_change: Callable[[], None]) -> None:
        super().__init__()
        self._storage = storage
        self._on_change = on_change
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(14)
        root.addWidget(self._build_import_group(), 1)
        root.addWidget(self._build_backup_group())

    # ----- Importación ------------------------------------------------------

    def _build_import_group(self) -> QGroupBox:
        group = QGroupBox("Importar encuesta desde Excel")
        layout = QVBoxLayout(group)

        intro = QLabel(
            "Carga un Excel exportado del formulario (Microsoft Forms) y la "
            "encuesta se creará <b>con su análisis listo</b>. Quedará de solo "
            "lectura: solo para ver sus resultados."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        button_row = QHBoxLayout()
        import_btn = QPushButton("📥  Importar encuesta desde Excel…")
        import_btn.setProperty("primary", True)
        import_btn.setMinimumHeight(48)
        import_btn.clicked.connect(self._on_import)
        button_row.addWidget(import_btn)
        button_row.addStretch()
        layout.addLayout(button_row)

        layout.addWidget(QLabel("<b>Encuestas importadas:</b>"))
        self._imported_list = QListWidget()
        layout.addWidget(self._imported_list, 1)

        remove_row = QHBoxLayout()
        remove_row.addStretch()
        remove_btn = QPushButton("Quitar la seleccionada")
        remove_btn.clicked.connect(self._on_remove_imported)
        remove_row.addWidget(remove_btn)
        layout.addLayout(remove_row)
        return group

    def _on_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Elige el Excel de la encuesta",
            "",
            "Hojas de cálculo (*.xlsx *.xls *.csv)",
        )
        if not path:
            return
        try:
            imported = import_survey_from_excel(Path(path))
        except (ValueError, OSError, KeyError) as exc:
            QMessageBox.critical(
                self, "No se pudo leer el Excel", f"Ocurrió un problema:\n{exc}"
            )
            return

        n_questions = len(imported.survey.questions)
        if n_questions == 0:
            QMessageBox.warning(
                self,
                "Sin preguntas",
                "No encontré preguntas con respuestas en este archivo.",
            )
            return

        confirm = QMessageBox.question(
            self,
            "Confirmar importación",
            f"Archivo: «{imported.survey.name}»\n\n"
            f"Detecté {n_questions} preguntas y {imported.respondents} respuestas.\n\n"
            "¿Importar y analizar?",
        )
        if confirm != QMessageBox.Yes:
            return

        try:
            self._storage.add_imported_survey(
                imported.survey, imported.counts, imported.texts
            )
        except StorageError as exc:
            QMessageBox.critical(self, "Error", str(exc))
            return

        self._on_change()
        QMessageBox.information(
            self,
            "Importada",
            f"«{imported.survey.name}» se importó con su análisis.\n"
            "Míralo en las pestañas «Resultados» y «Gráficos».",
        )

    def _on_remove_imported(self) -> None:
        item = self._imported_list.currentItem()
        if item is None:
            return
        survey_id = item.data(Qt.UserRole)
        survey = self._storage.survey_by_id(survey_id)
        if survey is None:
            return
        confirm = QMessageBox.question(
            self, "Quitar encuesta", f"¿Quitar «{survey.name}» y su análisis?"
        )
        if confirm == QMessageBox.Yes:
            self._storage.delete_survey(survey_id)
            self._on_change()

    # ----- Respaldo ---------------------------------------------------------

    def _build_backup_group(self) -> QGroupBox:
        group = QGroupBox("Respaldo de seguridad")
        layout = QHBoxLayout(group)
        layout.addWidget(
            QLabel("Guarda o recupera TODOS tus datos (encuestas y conteos).")
        )
        layout.addStretch()
        export_btn = QPushButton("Guardar respaldo…")
        export_btn.clicked.connect(self._on_export_backup)
        import_btn = QPushButton("Recuperar respaldo…")
        import_btn.clicked.connect(self._on_import_backup)
        layout.addWidget(export_btn)
        layout.addWidget(import_btn)
        return group

    def _on_export_backup(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar respaldo", "respaldo_encuestas.json", "Respaldo (*.json)"
        )
        if not path:
            return
        try:
            self._storage.export_backup(Path(path))
        except StorageError as exc:
            QMessageBox.critical(self, "Error", str(exc))
            return
        QMessageBox.information(self, "Respaldo", f"Respaldo guardado en:\n{path}")

    def _on_import_backup(self) -> None:
        confirm = QMessageBox.question(
            self,
            "Recuperar respaldo",
            "Esto reemplazará TODOS los datos actuales por los del respaldo. "
            "¿Continuar?",
        )
        if confirm != QMessageBox.Yes:
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Recuperar respaldo", "", "Respaldo (*.json)"
        )
        if not path:
            return
        try:
            self._storage.import_backup(Path(path))
        except StorageError as exc:
            QMessageBox.critical(self, "Error", str(exc))
            return
        self._on_change()
        QMessageBox.information(self, "Recuperado", "Datos recuperados correctamente.")

    # ----- Refresco ---------------------------------------------------------

    def refresh(self) -> None:
        self._imported_list.clear()
        for survey in self._storage.excel_surveys:
            label = f"{survey.name}   ·  {len(survey.questions)} preguntas"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, survey.id)
            self._imported_list.addItem(item)
