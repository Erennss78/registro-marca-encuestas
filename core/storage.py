"""Almacenamiento local en JSON.

Mantiene en memoria las encuestas y sus conteos agregados (tallies), y los
persiste en un archivo JSON dentro de `data/`. La escritura es atómica
(archivo temporal + reemplazo) para no corromper los datos si algo falla.
"""

from __future__ import annotations

import copy
import json
import os
import shutil
from pathlib import Path

from .models import Survey, Tally
from .serialization import store_from_dict, store_to_dict


def _empty_tally() -> dict:
    return {"counts": {}, "texts": {}}


class Storage:
    """Gestiona la carga, guardado y consulta de los datos de la app."""

    def __init__(self, data_dir: Path) -> None:
        self._data_dir = Path(data_dir)
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._path = self._data_dir / "store.json"
        self._surveys: list[Survey] = []
        # survey_id -> {"counts": {qid: {key: int}}, "texts": {qid: [str]}}
        self._tallies: dict[str, dict] = {}
        self.load()

    # ----- Carga / guardado -------------------------------------------------

    def load(self) -> None:
        """Carga los datos desde disco. Si no existe el archivo, arranca vacío."""
        if not self._path.exists():
            self._surveys, self._tallies = [], {}
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            self._surveys, tallies = store_from_dict(data)
            self._tallies = {
                sid: {"counts": t.counts, "texts": t.texts}
                for sid, t in tallies.items()
            }
        except (json.JSONDecodeError, KeyError, OSError) as exc:
            raise StorageError(
                f"No se pudo leer el archivo de datos ({self._path}): {exc}"
            ) from exc

    def save(self) -> None:
        """Guarda los datos en disco de forma atómica."""
        tallies = {
            sid: Tally(survey_id=sid, counts=raw["counts"], texts=raw["texts"])
            for sid, raw in self._tallies.items()
        }
        payload = store_to_dict(self._surveys, tallies)
        tmp = self._path.with_suffix(".json.tmp")
        try:
            tmp.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            os.replace(tmp, self._path)
        except OSError as exc:
            raise StorageError(f"No se pudo guardar los datos: {exc}") from exc

    # ----- Respaldo / restauración -----------------------------------------

    def export_backup(self, target: Path) -> None:
        """Copia el archivo de datos actual a una ruta elegida por el usuario."""
        self.save()
        shutil.copyfile(self._path, target)

    def import_backup(self, source: Path) -> None:
        """Reemplaza los datos actuales por los de un archivo de respaldo."""
        try:
            data = json.loads(Path(source).read_text(encoding="utf-8"))
            surveys, tallies = store_from_dict(data)
        except (json.JSONDecodeError, KeyError, OSError) as exc:
            raise StorageError(f"El archivo de respaldo no es válido: {exc}") from exc
        self._surveys = surveys
        self._tallies = {
            sid: {"counts": t.counts, "texts": t.texts} for sid, t in tallies.items()
        }
        self.save()

    # ----- Consultas --------------------------------------------------------

    @property
    def surveys(self) -> list[Survey]:
        return list(self._surveys)

    @property
    def manual_surveys(self) -> list[Survey]:
        """Encuestas creadas y contadas a mano (editables)."""
        return [s for s in self._surveys if not s.is_locked]

    @property
    def excel_surveys(self) -> list[Survey]:
        """Encuestas importadas de Excel (solo lectura)."""
        return [s for s in self._surveys if s.is_locked]

    def survey_by_id(self, survey_id: str) -> Survey | None:
        return next((s for s in self._surveys if s.id == survey_id), None)

    def get_tally(self, survey_id: str) -> Tally:
        """Devuelve una instantánea (copia) del conteo de una encuesta."""
        raw = self._tallies.get(survey_id, _empty_tally())
        return Tally(
            survey_id=survey_id,
            counts=copy.deepcopy(raw["counts"]),
            texts=copy.deepcopy(raw["texts"]),
        )

    # ----- Mutaciones de encuestas -----------------------------------------

    def add_survey(self, survey: Survey) -> None:
        self._surveys.append(survey)
        self.save()

    def add_imported_survey(
        self,
        survey: Survey,
        counts: dict[str, dict[str, int]],
        texts: dict[str, list[str]],
    ) -> Survey:
        """Agrega una encuesta importada de Excel (bloqueada) con sus conteos."""
        from dataclasses import replace

        locked = replace(survey, source="excel")
        self._surveys.append(locked)
        self._tallies[locked.id] = {
            "counts": copy.deepcopy(counts),
            "texts": copy.deepcopy(texts),
        }
        self.save()
        return locked

    def update_survey(self, survey: Survey) -> None:
        self._surveys = [survey if s.id == survey.id else s for s in self._surveys]
        self.save()

    def delete_survey(self, survey_id: str) -> None:
        """Elimina la encuesta y su conteo asociado."""
        self._surveys = [s for s in self._surveys if s.id != survey_id]
        self._tallies.pop(survey_id, None)
        self.save()

    # ----- Mutaciones de conteo --------------------------------------------

    def _raw(self, survey_id: str) -> dict:
        return self._tallies.setdefault(survey_id, _empty_tally())

    def increment(self, survey_id: str, question_id: str, key: str, delta: int = 1) -> int:
        """Suma `delta` al conteo de una opción (sin bajar de 0). Devuelve el nuevo valor."""
        counts = self._raw(survey_id)["counts"].setdefault(question_id, {})
        new_value = max(0, counts.get(key, 0) + delta)
        counts[key] = new_value
        self.save()
        return new_value

    def set_count(self, survey_id: str, question_id: str, key: str, value: int) -> None:
        """Fija directamente el conteo de una opción."""
        counts = self._raw(survey_id)["counts"].setdefault(question_id, {})
        counts[key] = max(0, int(value))
        self.save()

    def clear_question(self, survey_id: str, question_id: str) -> None:
        """Pone a cero todos los conteos (y textos) de una pregunta."""
        raw = self._raw(survey_id)
        raw["counts"].pop(question_id, None)
        raw["texts"].pop(question_id, None)
        self.save()

    def add_text(self, survey_id: str, question_id: str, text: str) -> None:
        texts = self._raw(survey_id)["texts"].setdefault(question_id, [])
        texts.append(text)
        self.save()

    def remove_text(self, survey_id: str, question_id: str, index: int) -> None:
        texts = self._raw(survey_id)["texts"].get(question_id, [])
        if 0 <= index < len(texts):
            texts.pop(index)
            self.save()


class StorageError(Exception):
    """Error al leer o escribir los datos en disco."""
