"""Tabulación de resultados a partir de los conteos agregados (tally)."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Question, Survey, Tally


@dataclass(frozen=True)
class QuestionResult:
    """Resultado tabulado de una sola pregunta."""

    question: Question
    labels: tuple[str, ...] = ()          # etiquetas de cada categoría
    counts: tuple[int, ...] = ()          # conteo por categoría (mismo orden)
    total_answered: int = 0               # total marcado en esta pregunta
    text_answers: tuple[str, ...] = ()    # solo para preguntas de texto

    @property
    def percentages(self) -> tuple[float, ...]:
        """Porcentaje por categoría sobre el total marcado en la pregunta."""
        if self.total_answered == 0:
            return tuple(0.0 for _ in self.counts)
        return tuple(round(c * 100 / self.total_answered, 1) for c in self.counts)

    @property
    def is_text(self) -> bool:
        return self.question.type == "text"


def _label_map(question: Question) -> list[tuple[str, str]]:
    """Devuelve pares (clave, etiqueta) para una pregunta cerrada.

    La clave es lo que se guarda en el conteo (id de opción o número de escala
    como texto); la etiqueta es lo que se muestra al usuario.
    """
    if question.type == "scale":
        return [(str(n), str(n)) for n in range(1, question.scale_max + 1)]
    return [(opt.id, opt.text) for opt in question.options]


def analyze_question(question: Question, tally: Tally) -> QuestionResult:
    """Tabula una pregunta a partir de su conteo agregado."""
    if question.type == "text":
        texts = tuple(t for t in tally.text_list(question.id) if t.strip())
        return QuestionResult(
            question=question,
            text_answers=texts,
            total_answered=len(texts),
        )

    pairs = _label_map(question)
    labels = tuple(label for _, label in pairs)
    counts = tuple(tally.count(question.id, key) for key, _ in pairs)
    return QuestionResult(
        question=question,
        labels=labels,
        counts=counts,
        total_answered=sum(counts),
    )


def analyze_survey(survey: Survey, tally: Tally) -> list[QuestionResult]:
    """Tabula todas las preguntas de una encuesta."""
    return [analyze_question(q, tally) for q in survey.questions]
