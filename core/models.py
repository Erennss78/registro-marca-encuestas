"""Modelos de datos de la aplicación de encuestas.

Todos los modelos son inmutables (frozen dataclasses). Para "modificar" un
objeto se crea una copia nueva con los cambios; nunca se muta en el sitio.
Esto evita efectos secundarios ocultos y facilita el guardado/restauración.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal

# Tipos de pregunta soportados.
QuestionType = Literal["single", "multiple", "scale", "text"]

QUESTION_TYPE_LABELS: dict[str, str] = {
    "single": "Opción múltiple (una respuesta)",
    "multiple": "Opción múltiple (varias respuestas)",
    "scale": "Escala (1 a N)",
    "text": "Respuesta abierta (texto)",
}


def new_id() -> str:
    """Genera un identificador único corto y estable."""
    return uuid.uuid4().hex


def now_iso() -> str:
    """Marca de tiempo en ISO 8601 (local)."""
    return datetime.now().isoformat(timespec="seconds")


@dataclass(frozen=True)
class Option:
    """Una opción de respuesta dentro de una pregunta cerrada."""

    text: str
    id: str = field(default_factory=new_id)


@dataclass(frozen=True)
class Question:
    """Una pregunta de la encuesta.

    - single/multiple: usan `options`.
    - scale: usa `scale_max` (1..scale_max), ignora `options`.
    - text: respuesta libre, ignora `options`.
    """

    text: str
    type: QuestionType = "single"
    options: tuple[Option, ...] = ()
    scale_max: int = 5
    id: str = field(default_factory=new_id)

    def with_option(self, text: str) -> "Question":
        """Devuelve una copia con una opción nueva agregada."""
        return replace(self, options=(*self.options, Option(text=text)))

    def without_option(self, option_id: str) -> "Question":
        """Devuelve una copia sin la opción indicada."""
        kept = tuple(o for o in self.options if o.id != option_id)
        return replace(self, options=kept)

    def is_closed(self) -> bool:
        """True si la pregunta tiene opciones contables (no texto libre)."""
        return self.type in ("single", "multiple", "scale")


@dataclass(frozen=True)
class Survey:
    """Una encuesta completa: nombre, descripción y sus preguntas."""

    name: str
    description: str = ""
    questions: tuple[Question, ...] = ()
    id: str = field(default_factory=new_id)
    created_at: str = field(default_factory=now_iso)
    # "manual" = creada y contada a mano; "excel" = importada (solo lectura).
    source: str = "manual"

    @property
    def is_locked(self) -> bool:
        """Las encuestas importadas de Excel son de solo lectura."""
        return self.source == "excel"

    def with_question(self, question: Question) -> "Survey":
        return replace(self, questions=(*self.questions, question))

    def replace_question(self, question: Question) -> "Survey":
        """Reemplaza una pregunta existente (por id) por una versión nueva."""
        updated = tuple(
            question if q.id == question.id else q for q in self.questions
        )
        return replace(self, questions=updated)

    def without_question(self, question_id: str) -> "Survey":
        kept = tuple(q for q in self.questions if q.id != question_id)
        return replace(self, questions=kept)

    def question_by_id(self, question_id: str) -> Question | None:
        return next((q for q in self.questions if q.id == question_id), None)


@dataclass(frozen=True)
class Tally:
    """Conteo agregado de una encuesta (no respuestas individuales).

    Pensado para digitalizar papeles ya recolectados: por cada pregunta se
    cuenta cuántas veces se marcó cada opción.

    - `counts` mapea question_id -> {clave_opción -> conteo}
        · single/multiple: la clave es el id de la opción
        · scale: la clave es el número como texto ("1".."N")
    - `texts` mapea question_id -> lista de respuestas abiertas (preguntas texto)

    Es una instantánea de solo lectura; las modificaciones las hace `Storage`.
    """

    survey_id: str
    counts: dict[str, dict[str, int]] = field(default_factory=dict)
    texts: dict[str, list[str]] = field(default_factory=dict)

    def count(self, question_id: str, key: str) -> int:
        return self.counts.get(question_id, {}).get(key, 0)

    def text_list(self, question_id: str) -> list[str]:
        return list(self.texts.get(question_id, []))

    def question_total(self, question_id: str) -> int:
        """Total marcado en una pregunta (suma de sus conteos)."""
        return sum(self.counts.get(question_id, {}).values())
