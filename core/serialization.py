"""Conversión entre modelos inmutables y diccionarios JSON-serializables."""

from __future__ import annotations

from .models import Option, Question, Survey, Tally


def option_to_dict(option: Option) -> dict:
    return {"id": option.id, "text": option.text}


def option_from_dict(data: dict) -> Option:
    return Option(id=data["id"], text=data["text"])


def question_to_dict(question: Question) -> dict:
    return {
        "id": question.id,
        "text": question.text,
        "type": question.type,
        "scale_max": question.scale_max,
        "options": [option_to_dict(o) for o in question.options],
    }


def question_from_dict(data: dict) -> Question:
    return Question(
        id=data["id"],
        text=data["text"],
        type=data.get("type", "single"),
        scale_max=int(data.get("scale_max", 5)),
        options=tuple(option_from_dict(o) for o in data.get("options", [])),
    )


def survey_to_dict(survey: Survey) -> dict:
    return {
        "id": survey.id,
        "name": survey.name,
        "description": survey.description,
        "created_at": survey.created_at,
        "source": survey.source,
        "questions": [question_to_dict(q) for q in survey.questions],
    }


def survey_from_dict(data: dict) -> Survey:
    return Survey(
        id=data["id"],
        name=data["name"],
        description=data.get("description", ""),
        created_at=data.get("created_at", ""),
        source=data.get("source", "manual"),
        questions=tuple(question_from_dict(q) for q in data.get("questions", [])),
    )


def tally_to_dict(tally: Tally) -> dict:
    return {"counts": tally.counts, "texts": tally.texts}


def tally_from_dict(survey_id: str, data: dict) -> Tally:
    raw_counts = data.get("counts", {})
    counts = {
        qid: {key: int(value) for key, value in opts.items()}
        for qid, opts in raw_counts.items()
    }
    texts = {qid: list(values) for qid, values in data.get("texts", {}).items()}
    return Tally(survey_id=survey_id, counts=counts, texts=texts)


def store_to_dict(surveys: list[Survey], tallies: dict[str, Tally]) -> dict:
    """Estructura completa que se persiste en disco."""
    return {
        "version": 2,
        "surveys": [survey_to_dict(s) for s in surveys],
        "tallies": {sid: tally_to_dict(t) for sid, t in tallies.items()},
    }


def store_from_dict(data: dict) -> tuple[list[Survey], dict[str, Tally]]:
    surveys = [survey_from_dict(s) for s in data.get("surveys", [])]
    tallies = {
        sid: tally_from_dict(sid, raw)
        for sid, raw in data.get("tallies", {}).items()
    }
    return surveys, tallies
