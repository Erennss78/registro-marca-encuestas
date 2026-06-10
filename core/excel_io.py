"""Lectura y escritura de archivos Excel.

- `export_results`: vuelca los conteos/porcentajes de una encuesta a un .xlsx.
- `read_excel_preview`: lee cualquier .xlsx/.csv para mostrar una vista previa
  (usado en la Fase 2 para integrar las encuestas ya digitales).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .analysis import QuestionResult
from .models import Survey


def export_results(
    survey: Survey, results: list[QuestionResult], target: Path
) -> None:
    """Escribe un Excel con una hoja resumen por cada pregunta cerrada."""
    target = Path(target)
    with pd.ExcelWriter(target, engine="openpyxl") as writer:
        index_rows = []
        for position, result in enumerate(results, start=1):
            question = result.question
            sheet = f"P{position}"
            index_rows.append(
                {"Hoja": sheet, "Pregunta": question.text, "Tipo": question.type}
            )

            if result.is_text:
                frame = pd.DataFrame({"Respuestas": list(result.text_answers)})
            else:
                frame = pd.DataFrame(
                    {
                        "Opción": list(result.labels),
                        "Conteo": list(result.counts),
                        "Porcentaje": [f"{p}%" for p in result.percentages],
                    }
                )
            frame.to_excel(writer, sheet_name=sheet, index=False)

        # Hoja índice al inicio para ubicar cada pregunta.
        index_df = pd.DataFrame(index_rows)
        index_df.to_excel(writer, sheet_name="Índice", index=False)


def read_excel_preview(source: Path, max_rows: int = 50) -> pd.DataFrame:
    """Lee un Excel o CSV y devuelve las primeras filas como DataFrame.

    Valida la extensión antes de leer; lanza ValueError si no es compatible.
    """
    source = Path(source)
    suffix = source.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        frame = pd.read_excel(source)
    elif suffix == ".csv":
        frame = pd.read_csv(source)
    else:
        raise ValueError(
            f"Formato no soportado: {suffix}. Usa .xlsx, .xls o .csv"
        )
    return frame.head(max_rows)
