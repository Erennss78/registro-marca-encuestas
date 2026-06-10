"""Diálogo modal para crear o editar una pregunta."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.models import QUESTION_TYPE_LABELS, Option, Question


class QuestionDialog(QDialog):
    """Captura los datos de una pregunta. Devuelve un `Question` al aceptar."""

    def __init__(self, parent: QWidget | None = None, question: Question | None = None):
        super().__init__(parent)
        self._editing = question
        self.setWindowTitle("Editar pregunta" if question else "Nueva pregunta")
        self.setMinimumWidth(460)
        self._build_ui()
        if question:
            self._load(question)
        self._update_visibility()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._text = QLineEdit()
        self._text.setPlaceholderText("Escribe el enunciado de la pregunta")
        form.addRow("Pregunta:", self._text)

        self._type = QComboBox()
        for key, label in QUESTION_TYPE_LABELS.items():
            self._type.addItem(label, key)
        self._type.currentIndexChanged.connect(self._update_visibility)
        form.addRow("Tipo:", self._type)

        self._scale_max = QSpinBox()
        self._scale_max.setRange(2, 10)
        self._scale_max.setValue(5)
        self._scale_row_label = QLabel("Máximo de la escala:")
        form.addRow(self._scale_row_label, self._scale_max)

        layout.addLayout(form)

        # Editor de opciones (para preguntas de opción múltiple).
        self._options_label = QLabel("Opciones de respuesta:")
        layout.addWidget(self._options_label)
        self._options = QListWidget()
        layout.addWidget(self._options)

        buttons_row = QHBoxLayout()
        self._add_opt = QPushButton("Agregar opción")
        self._add_opt.clicked.connect(self._on_add_option)
        self._edit_opt = QPushButton("Editar")
        self._edit_opt.clicked.connect(self._on_edit_option)
        self._del_opt = QPushButton("Quitar")
        self._del_opt.clicked.connect(self._on_remove_option)
        buttons_row.addWidget(self._add_opt)
        buttons_row.addWidget(self._edit_opt)
        buttons_row.addWidget(self._del_opt)
        buttons_row.addStretch()
        layout.addLayout(buttons_row)

        self._buttonbox = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        self._buttonbox.accepted.connect(self._on_accept)
        self._buttonbox.rejected.connect(self.reject)
        layout.addWidget(self._buttonbox)

    # ----- Estado -----------------------------------------------------------

    def _current_type(self) -> str:
        return self._type.currentData()

    def _load(self, question: Question) -> None:
        self._text.setText(question.text)
        index = self._type.findData(question.type)
        if index >= 0:
            self._type.setCurrentIndex(index)
        self._scale_max.setValue(question.scale_max)
        for opt in question.options:
            self._options.addItem(opt.text)

    def _update_visibility(self) -> None:
        qtype = self._current_type()
        is_options = qtype in ("single", "multiple")
        is_scale = qtype == "scale"
        self._options_label.setVisible(is_options)
        self._options.setVisible(is_options)
        self._add_opt.setVisible(is_options)
        self._edit_opt.setVisible(is_options)
        self._del_opt.setVisible(is_options)
        self._scale_row_label.setVisible(is_scale)
        self._scale_max.setVisible(is_scale)

    # ----- Acciones de opciones --------------------------------------------

    def _on_add_option(self) -> None:
        text, ok = QInputDialog.getText(self, "Nueva opción", "Texto de la opción:")
        if ok and text.strip():
            self._options.addItem(text.strip())

    def _on_edit_option(self) -> None:
        item = self._options.currentItem()
        if item is None:
            return
        text, ok = QInputDialog.getText(
            self, "Editar opción", "Texto de la opción:", text=item.text()
        )
        if ok and text.strip():
            item.setText(text.strip())

    def _on_remove_option(self) -> None:
        row = self._options.currentRow()
        if row >= 0:
            self._options.takeItem(row)

    # ----- Resultado --------------------------------------------------------

    def _on_accept(self) -> None:
        if not self._text.text().strip():
            QMessageBox.warning(self, "Falta el enunciado", "Escribe la pregunta.")
            return
        qtype = self._current_type()
        if qtype in ("single", "multiple") and self._options.count() < 2:
            QMessageBox.warning(
                self, "Faltan opciones", "Agrega al menos dos opciones de respuesta."
            )
            return
        self.accept()

    def result_question(self) -> Question:
        """Construye el `Question` a partir de los campos del diálogo."""
        qtype = self._current_type()
        texts = [self._options.item(i).text() for i in range(self._options.count())]

        if self._editing is not None:
            # Conservamos el id de la pregunta y reusamos ids de opción cuando
            # el texto coincide, para no romper respuestas ya capturadas.
            old_by_text = {o.text: o for o in self._editing.options}
            options = tuple(
                old_by_text.get(t, Option(text=t)) for t in texts
            )
            return replace(
                self._editing,
                text=self._text.text().strip(),
                type=qtype,
                options=options if qtype in ("single", "multiple") else (),
                scale_max=self._scale_max.value(),
            )

        options = tuple(Option(text=t) for t in texts)
        return Question(
            text=self._text.text().strip(),
            type=qtype,
            options=options if qtype in ("single", "multiple") else (),
            scale_max=self._scale_max.value(),
        )
