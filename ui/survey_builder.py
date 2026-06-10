"""Pestaña 'Encuestas': crear encuestas y editar sus preguntas."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.models import QUESTION_TYPE_LABELS, Survey
from core.storage import Storage

from .question_dialog import QuestionDialog


class SurveyBuilderView(QWidget):
    """Panel doble: encuestas a la izquierda, preguntas de la seleccionada a la derecha."""

    def __init__(self, storage: Storage, on_change: Callable[[], None]) -> None:
        super().__init__()
        self._storage = storage
        self._on_change = on_change
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        root = QHBoxLayout(self)

        # --- Columna izquierda: lista de encuestas ---
        left = QVBoxLayout()
        left.addWidget(QLabel("<b>Encuestas</b>"))
        self._survey_list = QListWidget()
        self._survey_list.currentItemChanged.connect(self._on_select_survey)
        left.addWidget(self._survey_list)

        survey_buttons = QHBoxLayout()
        new_btn = QPushButton("Nueva")
        new_btn.clicked.connect(self._on_new_survey)
        rename_btn = QPushButton("Renombrar")
        rename_btn.clicked.connect(self._on_rename_survey)
        del_btn = QPushButton("Eliminar")
        del_btn.clicked.connect(self._on_delete_survey)
        survey_buttons.addWidget(new_btn)
        survey_buttons.addWidget(rename_btn)
        survey_buttons.addWidget(del_btn)
        left.addLayout(survey_buttons)

        # --- Columna derecha: preguntas de la encuesta seleccionada ---
        right = QVBoxLayout()
        self._title = QLabel("<b>Preguntas</b>")
        right.addWidget(self._title)
        self._question_list = QListWidget()
        self._question_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self._question_list.itemDoubleClicked.connect(self._on_edit_question)
        right.addWidget(self._question_list)

        q_buttons = QHBoxLayout()
        add_q = QPushButton("Agregar pregunta")
        add_q.clicked.connect(self._on_add_question)
        edit_q = QPushButton("Editar")
        edit_q.clicked.connect(self._on_edit_question)
        up_q = QPushButton("▲")
        up_q.clicked.connect(lambda: self._move_question(-1))
        down_q = QPushButton("▼")
        down_q.clicked.connect(lambda: self._move_question(1))
        del_q = QPushButton("Quitar")
        del_q.clicked.connect(self._on_delete_question)
        for btn in (add_q, edit_q, up_q, down_q, del_q):
            q_buttons.addWidget(btn)
        q_buttons.addStretch()
        right.addLayout(q_buttons)

        root.addLayout(left, 1)
        root.addLayout(right, 2)

    # ----- Helpers ----------------------------------------------------------

    def _selected_survey(self) -> Survey | None:
        item = self._survey_list.currentItem()
        if item is None:
            return None
        survey_id = item.data(Qt.UserRole)
        return self._storage.survey_by_id(survey_id)

    def refresh(self) -> None:
        """Recarga la lista de encuestas conservando la selección si es posible."""
        current = self._selected_survey()
        current_id = current.id if current else None

        self._survey_list.blockSignals(True)
        self._survey_list.clear()
        for survey in self._storage.manual_surveys:
            item = QListWidgetItem(survey.name)
            item.setData(Qt.UserRole, survey.id)
            self._survey_list.addItem(item)
            if survey.id == current_id:
                self._survey_list.setCurrentItem(item)
        self._survey_list.blockSignals(False)

        if self._survey_list.currentItem() is None and self._survey_list.count():
            self._survey_list.setCurrentRow(0)
        self._reload_questions()

    def _reload_questions(self) -> None:
        survey = self._selected_survey()
        self._question_list.clear()
        if survey is None:
            self._title.setText("<b>Preguntas</b>")
            return
        self._title.setText(f"<b>Preguntas de: {survey.name}</b>")
        for position, question in enumerate(survey.questions, start=1):
            type_label = QUESTION_TYPE_LABELS.get(question.type, question.type)
            item = QListWidgetItem(f"{position}. {question.text}   ·  {type_label}")
            item.setData(Qt.UserRole, question.id)
            self._question_list.addItem(item)

    # ----- Acciones de encuesta --------------------------------------------

    def _on_select_survey(self) -> None:
        self._reload_questions()

    def _on_new_survey(self) -> None:
        name, ok = QInputDialog.getText(self, "Nueva encuesta", "Nombre de la encuesta:")
        if ok and name.strip():
            self._storage.add_survey(Survey(name=name.strip()))
            self._on_change()

    def _on_rename_survey(self) -> None:
        survey = self._selected_survey()
        if survey is None:
            return
        name, ok = QInputDialog.getText(
            self, "Renombrar encuesta", "Nuevo nombre:", text=survey.name
        )
        if ok and name.strip():
            self._storage.update_survey(replace(survey, name=name.strip()))
            self._on_change()

    def _on_delete_survey(self) -> None:
        survey = self._selected_survey()
        if survey is None:
            return
        confirm = QMessageBox.question(
            self,
            "Eliminar encuesta",
            f"¿Eliminar «{survey.name}» y todas sus respuestas capturadas?",
        )
        if confirm == QMessageBox.Yes:
            self._storage.delete_survey(survey.id)
            self._on_change()

    # ----- Acciones de pregunta --------------------------------------------

    def _selected_question_id(self) -> str | None:
        item = self._question_list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _on_add_question(self) -> None:
        survey = self._selected_survey()
        if survey is None:
            QMessageBox.information(self, "Sin encuesta", "Crea o elige una encuesta primero.")
            return
        dialog = QuestionDialog(self)
        if dialog.exec():
            updated = survey.with_question(dialog.result_question())
            self._storage.update_survey(updated)
            self._on_change()

    def _on_edit_question(self) -> None:
        survey = self._selected_survey()
        qid = self._selected_question_id()
        if survey is None or qid is None:
            return
        question = survey.question_by_id(qid)
        if question is None:
            return
        dialog = QuestionDialog(self, question=question)
        if dialog.exec():
            updated = survey.replace_question(dialog.result_question())
            self._storage.update_survey(updated)
            self._on_change()

    def _on_delete_question(self) -> None:
        survey = self._selected_survey()
        qid = self._selected_question_id()
        if survey is None or qid is None:
            return
        self._storage.update_survey(survey.without_question(qid))
        self._on_change()

    def _move_question(self, delta: int) -> None:
        survey = self._selected_survey()
        qid = self._selected_question_id()
        if survey is None or qid is None:
            return
        questions = list(survey.questions)
        index = next((i for i, q in enumerate(questions) if q.id == qid), -1)
        new_index = index + delta
        if index < 0 or not (0 <= new_index < len(questions)):
            return
        questions[index], questions[new_index] = questions[new_index], questions[index]
        self._storage.update_survey(replace(survey, questions=tuple(questions)))
        self._on_change()
        # Reseleccionar la pregunta movida.
        self._question_list.setCurrentRow(new_index)
