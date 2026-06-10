"""Estilo visual de la aplicación (QSS).

Tema claro, amigable y de letra grande, pensado para personas no técnicas:
botones amplios, buen contraste y mucho espacio.
"""

# Paleta
COLOR_BG = "#f4f6fb"
COLOR_SURFACE = "#ffffff"
COLOR_TEXT = "#1f2433"
COLOR_MUTED = "#5b6477"
COLOR_ACCENT = "#2f6df6"
COLOR_ACCENT_HOVER = "#205bd6"
COLOR_BORDER = "#d7deea"

APP_STYLE = f"""
* {{
    font-size: 15px;
    color: {COLOR_TEXT};
}}

QMainWindow, QWidget {{
    background: {COLOR_BG};
}}

/* --- Pestañas grandes y claras --- */
QTabWidget::pane {{
    border: 1px solid {COLOR_BORDER};
    border-radius: 12px;
    background: {COLOR_SURFACE};
    top: -1px;
}}
QTabBar::tab {{
    background: transparent;
    color: {COLOR_MUTED};
    padding: 12px 22px;
    margin-right: 4px;
    font-size: 16px;
    font-weight: 600;
    border: none;
}}
QTabBar::tab:selected {{
    color: {COLOR_ACCENT};
    border-bottom: 3px solid {COLOR_ACCENT};
}}
QTabBar::tab:hover {{
    color: {COLOR_TEXT};
}}

/* --- Botones --- */
QPushButton {{
    background: {COLOR_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
    padding: 9px 16px;
    font-size: 15px;
}}
QPushButton:hover {{
    border-color: {COLOR_ACCENT};
    color: {COLOR_ACCENT};
}}
QPushButton:pressed {{
    background: #eef3ff;
}}

/* Botón primario: clase dinámica "primary" */
QPushButton[primary="true"] {{
    background: {COLOR_ACCENT};
    color: #ffffff;
    border: none;
    font-size: 16px;
    font-weight: 600;
    padding: 12px 20px;
}}
QPushButton[primary="true"]:hover {{
    background: {COLOR_ACCENT_HOVER};
    color: #ffffff;
}}

/* Botón contador "+": clase dinámica "counter" */
QPushButton[counter="true"] {{
    text-align: left;
    font-size: 17px;
    font-weight: 600;
    padding: 14px 18px;
    background: #eef3ff;
    border: 1px solid {COLOR_BORDER};
}}
QPushButton[counter="true"]:hover {{
    background: #e0eaff;
    border-color: {COLOR_ACCENT};
    color: {COLOR_TEXT};
}}

/* --- Campos --- */
QComboBox, QSpinBox, QLineEdit {{
    background: {COLOR_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 15px;
}}
QComboBox:focus, QSpinBox:focus, QLineEdit:focus {{
    border-color: {COLOR_ACCENT};
}}

/* --- Listas y tablas --- */
QListWidget, QTableWidget {{
    background: {COLOR_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 10px;
    padding: 4px;
}}
QListWidget::item {{
    padding: 8px 6px;
    border-radius: 6px;
}}
QListWidget::item:selected {{
    background: #eef3ff;
    color: {COLOR_TEXT};
}}
QHeaderView::section {{
    background: #eef1f7;
    padding: 8px;
    border: none;
    font-weight: 600;
}}

/* --- Marcos de pregunta --- */
QFrame[card="true"] {{
    background: {COLOR_SURFACE};
    border: 1px solid {COLOR_BORDER};
    border-radius: 12px;
}}

QGroupBox {{
    border: 1px solid {COLOR_BORDER};
    border-radius: 12px;
    margin-top: 14px;
    padding: 14px;
    background: {COLOR_SURFACE};
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: {COLOR_MUTED};
}}
"""
