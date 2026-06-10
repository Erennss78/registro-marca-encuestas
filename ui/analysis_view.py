"""Pestaña 'Análisis': tablas de conteos y porcentajes por pregunta."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.analysis import QuestionResult, analyze_survey
from core.excel_io import export_results
from core.models import Survey
from core.storage import Storage


class AnalysisView(QWidget):
    """Muestra, por encuesta, una tabla resumida de cada pregunta."""

    def __init__(self, storage: Storage) -> None:
        super().__init__()
        self._storage = storage
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Encuesta:"))
        self._survey_combo = QComboBox()
        self._survey_combo.currentIndexChanged.connect(self._rebuild)
        top.addWidget(self._survey_combo, 1)
        self._summary = QLabel("")
        top.addWidget(self._summary)
        export_btn = QPushButton("Exportar a Excel…")
        export_btn.clicked.connect(self._on_export)
        top.addWidget(export_btn)
        root.addLayout(top)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._host = QWidget()
        self._host_layout = QVBoxLayout(self._host)
        self._host_layout.setAlignment(Qt.AlignTop)
        self._scroll.setWidget(self._host)
        root.addWidget(self._scroll, 1)

    def refresh(self) -> None:
        current_id = self._survey_combo.currentData()
        self._survey_combo.blockSignals(True)
        self._survey_combo.clear()
        for survey in self._storage.surveys:
            suffix = "  (de Excel)" if survey.is_locked else ""
            self._survey_combo.addItem(f"{survey.name}{suffix}", survey.id)
        index = self._survey_combo.findData(current_id)
        if index >= 0:
            self._survey_combo.setCurrentIndex(index)
        self._survey_combo.blockSignals(False)
        self._rebuild()

    def _current_survey(self) -> Survey | None:
        survey_id = self._survey_combo.currentData()
        return self._storage.survey_by_id(survey_id) if survey_id else None

    def _on_export(self) -> None:
        survey = self._current_survey()
        if survey is None:
            QMessageBox.information(self, "Sin encuesta", "Elige una encuesta primero.")
            return
        tally = self._storage.get_tally(survey.id)
        results = analyze_survey(survey, tally)
        if max((r.total_answered for r in results), default=0) == 0:
            QMessageBox.information(
                self, "Sin datos", "Esta encuesta no tiene conteos para exportar."
            )
            return
        default = f"resultados_{survey.name}.xlsx".replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar resultados", default, "Excel (*.xlsx)"
        )
        if not path:
            return
        try:
            export_results(survey, results, Path(path))
        except (OSError, ValueError) as exc:
            QMessageBox.critical(self, "Error", f"No se pudo exportar: {exc}")
            return
        QMessageBox.information(self, "Exportado", f"Resultados guardados en:\n{path}")

    def _clear(self) -> None:
        while self._host_layout.count():
            item = self._host_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild(self) -> None:
        self._clear()
        survey = self._current_survey()
        if survey is None:
            self._summary.setText("")
            self._host_layout.addWidget(QLabel("No hay encuestas para analizar."))
            return

        tally = self._storage.get_tally(survey.id)
        results = analyze_survey(survey, tally)
        max_total = max((r.total_answered for r in results), default=0)
        self._summary.setText(
            f"Respuestas (máximo por pregunta): <b>{max_total}</b>"
        )
        if max_total == 0:
            self._host_layout.addWidget(
                QLabel("Aún no hay conteos capturados para esta encuesta.")
            )
            return

        for position, result in enumerate(results, start=1):
            self._host_layout.addWidget(self._build_result_block(position, result))

    def _build_result_block(self, position: int, result: QuestionResult) -> QWidget:
        block = QWidget()
        layout = QVBoxLayout(block)
        title = QLabel(f"<b>{position}. {result.question.text}</b>")
        title.setWordWrap(True)
        layout.addWidget(title)

        if result.is_text:
            layout.addWidget(QLabel(f"Respuestas abiertas ({result.total_answered}):"))
            for answer in result.text_answers:
                item = QLabel(f"•  {answer}")
                item.setWordWrap(True)
                layout.addWidget(item)
            return block

        layout.addWidget(self._build_table(result))
        layout.addWidget(
            QLabel(f"<i>Respondieron esta pregunta: {result.total_answered}</i>")
        )
        return block

    def _build_table(self, result: QuestionResult) -> QTableWidget:
        percentages = result.percentages
        table = QTableWidget(len(result.labels), 3)
        table.setHorizontalHeaderLabels(["Opción", "Conteo", "Porcentaje"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        for row, label in enumerate(result.labels):
            table.setItem(row, 0, QTableWidgetItem(label))
            table.setItem(row, 1, QTableWidgetItem(str(result.counts[row])))
            table.setItem(row, 2, QTableWidgetItem(f"{percentages[row]}%"))
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        # Altura compacta acorde al número de filas.
        row_height = table.verticalHeader().defaultSectionSize()
        table.setMaximumHeight(row_height * (len(result.labels) + 1) + 8)
        return table
