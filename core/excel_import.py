"""Importación automática de encuestas desde Excel (formato Microsoft Forms).

Lee un archivo exportado de MS Forms (una fila por respuesta) y construye
automáticamente una encuesta con sus preguntas y los conteos ya tabulados,
detectando el tipo de cada pregunta (opción única, opción múltiple o texto).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .models import Option, Question, Survey

# Columnas de metadatos de MS Forms que no son preguntas.
_META_COLUMNS = {
    "id",
    "hora de inicio",
    "hora de finalización",
    "hora de finalizacion",
    "correo electrónico",
    "correo electronico",
    "nombre",
    "total de puntos",
    "comentarios del cuestionario",
    "hora de la última modificación",
    "hora de la ultima modificacion",
}
# Prefijos de columnas auxiliares de MS Forms (puntaje/comentario por pregunta).
_META_PREFIXES = ("puntos:", "comentarios:")

# Umbrales de detección de tipo de pregunta.
_MAX_OPTIONS_FOR_SINGLE = 12   # más categorías que esto => probablemente texto
_TEXT_AVG_LEN = 25             # respuestas largas en promedio => texto
_TEXT_UNIQUE_RATIO = 0.7       # casi todas distintas => texto
_MULTI_SEPARATOR = ";"


@dataclass(frozen=True)
class ImportedSurvey:
    """Resultado de importar: la encuesta más sus conteos ya tabulados."""

    survey: Survey
    counts: dict[str, dict[str, int]] = field(default_factory=dict)
    texts: dict[str, list[str]] = field(default_factory=dict)
    respondents: int = 0
    skipped_columns: tuple[str, ...] = ()


def _clean(value: object) -> str:
    """Normaliza un valor a texto: quita espacios duros y recorta."""
    return str(value).replace("\xa0", " ").strip()


def _is_metadata(header: str) -> bool:
    low = header.lower()
    if low in _META_COLUMNS:
        return True
    return low.startswith(_META_PREFIXES)


def _series_values(series: pd.Series) -> list[str]:
    """Valores limpios y no vacíos de una columna."""
    out = []
    for raw in series.dropna().tolist():
        text = _clean(raw)
        if text:
            out.append(text)
    return out


def _looks_multiple(values: list[str]) -> bool:
    """True si las respuestas combinan varias opciones con ';'."""
    with_sep = sum(1 for v in values if _MULTI_SEPARATOR in v)
    return with_sep > 0


def _looks_text(values: list[str]) -> bool:
    """True si la columna parece respuesta abierta y no categorías."""
    if not values:
        return False
    unique = set(values)
    avg_len = sum(len(v) for v in values) / len(values)
    unique_ratio = len(unique) / len(values)
    if len(unique) > _MAX_OPTIONS_FOR_SINGLE:
        return True
    if avg_len > _TEXT_AVG_LEN and unique_ratio >= _TEXT_UNIQUE_RATIO:
        return True
    return False


def _ordered_unique(items: list[str]) -> list[str]:
    """Únicos preservando el orden de aparición."""
    seen: dict[str, None] = {}
    for item in items:
        seen.setdefault(item, None)
    return list(seen.keys())


def _split_multiple(value: str) -> list[str]:
    return [part.strip() for part in value.split(_MULTI_SEPARATOR) if part.strip()]


def _build_single(header: str, values: list[str]) -> tuple[Question, dict[str, int]]:
    labels = _ordered_unique(values)
    options = tuple(Option(text=label) for label in labels)
    question = Question(text=header, type="single", options=options)
    label_to_id = {opt.text: opt.id for opt in options}
    counts = {opt.id: 0 for opt in options}
    for value in values:
        counts[label_to_id[value]] += 1
    return question, counts


def _build_multiple(header: str, values: list[str]) -> tuple[Question, dict[str, int]]:
    all_parts = [part for value in values for part in _split_multiple(value)]
    labels = _ordered_unique(all_parts)
    options = tuple(Option(text=label) for label in labels)
    question = Question(text=header, type="multiple", options=options)
    label_to_id = {opt.text: opt.id for opt in options}
    counts = {opt.id: 0 for opt in options}
    for value in values:
        for part in _split_multiple(value):
            counts[label_to_id[part]] += 1
    return question, counts


def import_survey_from_excel(path: Path, sheet: int | str = 0) -> ImportedSurvey:
    """Construye una `ImportedSurvey` a partir de un Excel de MS Forms."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        frame = pd.read_excel(path, sheet_name=sheet)
    elif suffix == ".csv":
        frame = pd.read_csv(path)
    else:
        raise ValueError(f"Formato no soportado: {suffix}. Usa .xlsx, .xls o .csv")

    questions: list[Question] = []
    counts: dict[str, dict[str, int]] = {}
    texts: dict[str, list[str]] = {}
    skipped: list[str] = []

    for raw_header in frame.columns:
        header = _clean(raw_header)
        if not header or _is_metadata(header):
            skipped.append(header)
            continue

        values = _series_values(frame[raw_header])
        if not values:
            skipped.append(header)  # pregunta sin respuestas
            continue

        if _looks_multiple(values):
            question, qcounts = _build_multiple(header, values)
            questions.append(question)
            counts[question.id] = qcounts
        elif _looks_text(values):
            question = Question(text=header, type="text")
            questions.append(question)
            texts[question.id] = values
        else:
            question, qcounts = _build_single(header, values)
            questions.append(question)
            counts[question.id] = qcounts

    survey = Survey(name=path.stem, questions=tuple(questions))
    respondents = int(frame.shape[0])
    return ImportedSurvey(
        survey=survey,
        counts=counts,
        texts=texts,
        respondents=respondents,
        skipped_columns=tuple(skipped),
    )
