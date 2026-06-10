"""Ventana principal: contiene las pestañas de la aplicación."""

from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QTabWidget, QWidget

from core.storage import Storage

from .analysis_view import AnalysisView
from .capture_view import CaptureView
from .charts_view import ChartsView
from .excel_view import ExcelView
from .survey_builder import SurveyBuilderView


class MainWindow(QMainWindow):
    """Ventana raíz con una pestaña por cada función de la app."""

    def __init__(self, storage: Storage) -> None:
        super().__init__()
        self._storage = storage
        self.setWindowTitle("Registro de Marca — Encuestas")
        self.resize(1040, 720)

        self._tabs = QTabWidget()
        self.setCentralWidget(self._tabs)

        # Cada vista recibe el almacenamiento y un callback para avisar cambios.
        # El orden sigue el flujo de trabajo: crear/importar → contar → ver.
        self._views = {
            "1 · Mis encuestas": SurveyBuilderView(storage, self._on_data_changed),
            "2 · Importar de Excel": ExcelView(storage, self._on_data_changed),
            "3 · Contar respuestas": CaptureView(storage, self._on_data_changed),
            "4 · Resultados": AnalysisView(storage),
            "5 · Gráficos": ChartsView(storage),
        }
        for title, view in self._views.items():
            self._tabs.addTab(view, title)

        # Al cambiar de pestaña, refrescamos la vista que se muestra.
        self._tabs.currentChanged.connect(self._refresh_current)

    def _on_data_changed(self) -> None:
        """Una vista modificó los datos: refrescamos todas las vistas."""
        for view in self._views.values():
            refresh = getattr(view, "refresh", None)
            if callable(refresh):
                refresh()

    def _refresh_current(self, index: int) -> None:
        widget: QWidget = self._tabs.widget(index)
        refresh = getattr(widget, "refresh", None)
        if callable(refresh):
            refresh()
