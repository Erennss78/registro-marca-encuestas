"""Pestaña 'Gráficos': barras o pastel por pregunta usando matplotlib."""

from __future__ import annotations

import matplotlib

matplotlib.use("QtAgg")  # backend Qt, debe fijarse antes de importar pyplot

from matplotlib.backends.backend_qtagg import (  # noqa: E402
    FigureCanvasQTAgg as FigureCanvas,
)
from matplotlib.backends.backend_qtagg import (  # noqa: E402
    NavigationToolbar2QT as NavigationToolbar,
)
from matplotlib.figure import Figure  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.analysis import analyze_question  # noqa: E402
from core.models import Survey  # noqa: E402
from core.storage import Storage  # noqa: E402


class ChartsView(QWidget):
    """Grafica las preguntas cerradas de la encuesta seleccionada."""

    def __init__(self, storage: Storage) -> None:
        super().__init__()
        self._storage = storage
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Encuesta:"))
        self._survey_combo = QComboBox()
        self._survey_combo.currentIndexChanged.connect(self._on_survey_changed)
        controls.addWidget(self._survey_combo, 2)

        controls.addWidget(QLabel("Pregunta:"))
        self._question_combo = QComboBox()
        self._question_combo.currentIndexChanged.connect(self._draw)
        controls.addWidget(self._question_combo, 3)

        controls.addWidget(QLabel("Tipo:"))
        self._chart_combo = QComboBox()
        self._chart_combo.addItem("Barras", "bar")
        self._chart_combo.addItem("Pastel", "pie")
        self._chart_combo.currentIndexChanged.connect(self._draw)
        controls.addWidget(self._chart_combo, 1)

        save_btn = QPushButton("Guardar imagen")
        save_btn.clicked.connect(self._on_save_image)
        controls.addWidget(save_btn)
        root.addLayout(controls)

        self._figure = Figure(figsize=(6, 4), layout="constrained")
        self._canvas = FigureCanvas(self._figure)
        root.addWidget(NavigationToolbar(self._canvas, self))
        root.addWidget(self._canvas, 1)

    # ----- Datos ------------------------------------------------------------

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
        self._reload_questions()

    def _current_survey(self) -> Survey | None:
        survey_id = self._survey_combo.currentData()
        return self._storage.survey_by_id(survey_id) if survey_id else None

    def _on_survey_changed(self) -> None:
        self._reload_questions()

    def _reload_questions(self) -> None:
        self._question_combo.blockSignals(True)
        self._question_combo.clear()
        survey = self._current_survey()
        if survey is not None:
            for position, question in enumerate(survey.questions, start=1):
                if question.is_closed():
                    self._question_combo.addItem(
                        f"{position}. {question.text}", question.id
                    )
        self._question_combo.blockSignals(False)
        self._draw()

    # ----- Dibujo -----------------------------------------------------------

    def _draw(self) -> None:
        self._figure.clear()
        survey = self._current_survey()
        question_id = self._question_combo.currentData()
        if survey is None or question_id is None:
            self._canvas.draw()
            return

        question = survey.question_by_id(question_id)
        if question is None:
            self._canvas.draw()
            return

        result = analyze_question(question, self._storage.get_tally(survey.id))
        axes = self._figure.add_subplot(111)

        if result.total_answered == 0:
            axes.text(0.5, 0.5, "Sin respuestas aún", ha="center", va="center")
            axes.axis("off")
            self._canvas.draw()
            return

        labels = list(result.labels)
        counts = list(result.counts)
        chart_type = self._chart_combo.currentData()

        if chart_type == "pie":
            shown = [(lbl, c) for lbl, c in zip(labels, counts) if c > 0]
            if shown:
                pie_labels, pie_counts = zip(*shown)
                axes.pie(pie_counts, labels=pie_labels, autopct="%1.1f%%", startangle=90)
                axes.axis("equal")
        else:
            positions = range(len(labels))
            axes.bar(positions, counts)
            axes.set_xticks(list(positions))
            axes.set_xticklabels(labels, rotation=20, ha="right")
            axes.set_ylabel("Conteo")
            for x, count in zip(positions, counts):
                axes.text(x, count, str(count), ha="center", va="bottom")

        axes.set_title(question.text, fontsize=10)
        self._canvas.draw()

    def _on_save_image(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        survey = self._current_survey()
        if survey is None or self._question_combo.currentData() is None:
            QMessageBox.information(self, "Sin gráfico", "No hay gráfico para guardar.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Guardar gráfico", "grafico.png", "Imagen PNG (*.png)"
        )
        if path:
            self._figure.savefig(path, dpi=150)
            QMessageBox.information(self, "Guardado", f"Imagen guardada en:\n{path}")
