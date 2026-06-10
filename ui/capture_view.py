"""Pestaña 'Capturar': conteo agregado por pregunta (estilo contador/tally).

Flujo pensado para digitalizar papeles ya recolectados: por cada pregunta,
se presiona el botón de una opción tantas veces como respuestas haya de esa
opción. También se puede escribir el total directamente.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.models import Question, Survey
from core.storage import Storage


class CaptureView(QWidget):
    """Genera un tablero de contadores según las preguntas de la encuesta elegida."""

    def __init__(self, storage: Storage, on_change: Callable[[], None]) -> None:
        super().__init__()
        self._storage = storage
        self._on_change = on_change
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("Encuesta:"))
        self._survey_combo = QComboBox()
        self._survey_combo.currentIndexChanged.connect(self._rebuild_form)
        top.addWidget(self._survey_combo, 1)
        top.addWidget(
            QLabel("<i>Presiona la opción una vez por cada respuesta del papel.</i>")
        )
        root.addLayout(top)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._form_host = QWidget()
        self._form_layout = QVBoxLayout(self._form_host)
        self._form_layout.setAlignment(Qt.AlignTop)
        self._scroll.setWidget(self._form_host)
        root.addWidget(self._scroll, 1)

    # ----- Construcción -----------------------------------------------------

    def refresh(self) -> None:
        current_id = self._survey_combo.currentData()
        self._survey_combo.blockSignals(True)
        self._survey_combo.clear()
        for survey in self._storage.manual_surveys:
            self._survey_combo.addItem(survey.name, survey.id)
        index = self._survey_combo.findData(current_id)
        if index >= 0:
            self._survey_combo.setCurrentIndex(index)
        self._survey_combo.blockSignals(False)
        self._rebuild_form()

    def _current_survey(self) -> Survey | None:
        survey_id = self._survey_combo.currentData()
        return self._storage.survey_by_id(survey_id) if survey_id else None

    def _clear_form(self) -> None:
        while self._form_layout.count():
            item = self._form_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild_form(self) -> None:
        self._clear_form()
        survey = self._current_survey()
        if survey is None:
            self._form_layout.addWidget(
                QLabel("No hay encuestas. Crea una en la pestaña «Encuestas».")
            )
            return
        if not survey.questions:
            self._form_layout.addWidget(
                QLabel("Esta encuesta no tiene preguntas todavía.")
            )
            return
        for position, question in enumerate(survey.questions, start=1):
            self._form_layout.addWidget(
                self._build_question_block(survey.id, position, question)
            )

    def _build_question_block(
        self, survey_id: str, position: int, question: Question
    ) -> QWidget:
        block = QFrame()
        block.setProperty("card", True)
        layout = QVBoxLayout(block)

        header = QHBoxLayout()
        title = QLabel(f"<b>{position}. {question.text}</b>")
        title.setWordWrap(True)
        header.addWidget(title, 1)
        total_label = QLabel()
        header.addWidget(total_label)
        reset_btn = QPushButton("Reiniciar")
        header.addWidget(reset_btn)
        layout.addLayout(header)

        if question.type == "text":
            self._build_text_block(layout, survey_id, question, total_label, reset_btn)
        else:
            self._build_counter_block(
                layout, survey_id, question, total_label, reset_btn
            )
        return block

    # ----- Preguntas cerradas (contadores) ---------------------------------

    def _build_counter_block(
        self,
        layout: QVBoxLayout,
        survey_id: str,
        question: Question,
        total_label: QLabel,
        reset_btn: QPushButton,
    ) -> None:
        tally = self._storage.get_tally(survey_id)
        spinboxes: list[QSpinBox] = []

        def update_total() -> None:
            total = sum(sb.value() for sb in spinboxes)
            total_label.setText(f"Total: <b>{total}</b>")

        for key, label in self._option_pairs(question):
            row = QHBoxLayout()
            plus = QPushButton(f"＋  {label}")
            plus.setProperty("counter", True)
            plus.setMinimumHeight(48)
            spin = QSpinBox()
            spin.setRange(0, 1_000_000)
            spin.setValue(tally.count(question.id, key))
            spin.setFixedWidth(96)
            spin.setMinimumHeight(44)
            spin.setAlignment(Qt.AlignCenter)
            minus = QPushButton("−")
            minus.setFixedWidth(48)
            minus.setMinimumHeight(44)
            spinboxes.append(spin)

            # +1: incrementa en almacenamiento y refleja en el spin.
            def on_plus(_=False, q=question, k=key, sb=spin) -> None:
                value = self._storage.increment(survey_id, q.id, k, 1)
                self._set_spin(sb, value)
                update_total()
                self._on_change()

            # −1: decrementa (sin bajar de 0).
            def on_minus(_=False, q=question, k=key, sb=spin) -> None:
                value = self._storage.increment(survey_id, q.id, k, -1)
                self._set_spin(sb, value)
                update_total()
                self._on_change()

            # Edición directa del número.
            def on_edit(value, q=question, k=key) -> None:
                self._storage.set_count(survey_id, q.id, k, value)
                update_total()
                self._on_change()

            plus.clicked.connect(on_plus)
            minus.clicked.connect(on_minus)
            spin.valueChanged.connect(on_edit)

            row.addWidget(plus, 1)
            row.addWidget(spin)
            row.addWidget(minus)
            layout.addLayout(row)

        def on_reset(_=False, q=question) -> None:
            confirm = QMessageBox.question(
                self, "Reiniciar pregunta", f"¿Poner a cero «{q.text}»?"
            )
            if confirm != QMessageBox.Yes:
                return
            self._storage.clear_question(survey_id, q.id)
            for sb in spinboxes:
                self._set_spin(sb, 0)
            update_total()
            self._on_change()

        reset_btn.clicked.connect(on_reset)
        update_total()

    def _option_pairs(self, question: Question) -> list[tuple[str, str]]:
        if question.type == "scale":
            return [(str(n), str(n)) for n in range(1, question.scale_max + 1)]
        return [(opt.id, opt.text) for opt in question.options]

    @staticmethod
    def _set_spin(spin: QSpinBox, value: int) -> None:
        """Actualiza el spin sin disparar su señal de edición."""
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)

    # ----- Preguntas de texto ----------------------------------------------

    def _build_text_block(
        self,
        layout: QVBoxLayout,
        survey_id: str,
        question: Question,
        total_label: QLabel,
        reset_btn: QPushButton,
    ) -> None:
        tally = self._storage.get_tally(survey_id)
        listing = QListWidget()
        listing.addItems(tally.text_list(question.id))

        def update_total() -> None:
            total_label.setText(f"Total: <b>{listing.count()}</b>")

        entry_row = QHBoxLayout()
        edit = QLineEdit()
        edit.setPlaceholderText("Escribe una respuesta y presiona Agregar")
        add_btn = QPushButton("Agregar")
        remove_btn = QPushButton("Quitar")
        entry_row.addWidget(edit, 1)
        entry_row.addWidget(add_btn)
        entry_row.addWidget(remove_btn)
        layout.addLayout(entry_row)
        layout.addWidget(listing)

        def on_add(_=False, q=question) -> None:
            text = edit.text().strip()
            if not text:
                return
            self._storage.add_text(survey_id, q.id, text)
            listing.addItem(text)
            edit.clear()
            update_total()
            self._on_change()

        def on_remove(_=False, q=question) -> None:
            row = listing.currentRow()
            if row < 0:
                return
            self._storage.remove_text(survey_id, q.id, row)
            listing.takeItem(row)
            update_total()
            self._on_change()

        def on_reset(_=False, q=question) -> None:
            confirm = QMessageBox.question(
                self, "Reiniciar pregunta", f"¿Borrar todas las respuestas de «{q.text}»?"
            )
            if confirm != QMessageBox.Yes:
                return
            self._storage.clear_question(survey_id, q.id)
            listing.clear()
            update_total()
            self._on_change()

        add_btn.clicked.connect(on_add)
        edit.returnPressed.connect(on_add)
        remove_btn.clicked.connect(on_remove)
        reset_btn.clicked.connect(on_reset)
        update_total()
