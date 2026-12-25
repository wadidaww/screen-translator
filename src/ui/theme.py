"""Colours and styling shared by every window. Follows the system's light or dark mode."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QGuiApplication, QPalette
from PyQt6.QtWidgets import QApplication

# Brand: a station sign (petrol) and a lit lamp (marigold). Same in light and dark.
SIGN = "#0E4F56"
SIGN_FIELD = "#1C616A"
SIGN_MUTED = "#B5D3D5"
LAMP = "#F4B740"
LAMP_HOVER = "#FFC95E"
ON_LAMP = "#10292C"

LIGHT = {
    "page": "#F5F8F8",
    "panel": "#E3ECEC",
    "field": "#FFFFFF",
    "ink": "#10292C",
    "muted": "#4C6467",
    "line": "#B4C6C8",
    "accent": "#0E6A73",
}
DARK = {
    "page": "#0D1B1E",
    "panel": "#182B2F",
    "field": "#21393E",
    "ink": "#E4EEEE",
    "muted": "#9DB5B7",
    "line": "#3A5357",
    "accent": "#7CCBD1",
}

STYLE = """
QLabel[role="title"] {{ font-size: 17px; font-weight: 600; }}
QLabel[role="muted"] {{ color: {muted}; }}
QFrame#sign {{ background: {sign}; border-radius: 16px; }}
QFrame#sign QLabel {{ color: {sign_muted}; }}
QFrame#sign QComboBox {{
    background: {sign_field}; color: white; border: 1px solid transparent; border-radius: 8px;
    font-size: 19px; font-weight: 600; padding: 6px 10px;
}}
QFrame#sign QComboBox::drop-down {{ border: none; width: 30px; }}
QFrame#sign QComboBox:focus {{ border-color: {lamp}; }}
QFrame#sign QPushButton {{
    background: transparent; color: white; border: 1px solid {sign_muted}; border-radius: 8px;
    padding: 7px 14px;
}}
QFrame#sign QPushButton:hover {{ background: {sign_field}; }}
QFrame#sign QPushButton:focus {{ border-color: {lamp}; }}
QFrame#sign QPushButton:disabled {{ color: {sign_muted}; border-color: {sign_field}; }}
QFrame#preview {{ background: {panel}; border-radius: 8px; }}
QLineEdit {{
    background: {field}; border: 1px solid {line}; border-radius: 6px; padding: 5px 8px;
}}
QLineEdit:focus {{ border-color: {accent}; }}
QPushButton {{
    background: transparent; color: {accent}; border: 1px solid {line}; border-radius: 8px;
    padding: 8px 16px; font-weight: 600;
}}
QPushButton:hover, QPushButton:focus {{ border-color: {accent}; }}
QPushButton[role="primary"] {{
    background: {lamp}; color: {on_lamp}; border: 1px solid {lamp}; padding: 9px 24px;
}}
QPushButton[role="primary"]:hover {{ background: {lamp_hover}; }}
QPushButton[role="primary"]:focus {{ border-color: {ink}; }}
QListWidget {{ background: {page}; border: none; outline: none; }}
QMenu {{
    background: {field}; color: {ink}; border: 1px solid {line}; padding: 6px;
}}
QMenu::item {{ padding: 8px 28px 8px 26px; border-radius: 6px; }}
QMenu::item:selected {{ background: {panel}; }}
QMenu::separator {{ height: 1px; background: {line}; margin: 6px 8px; }}
"""


def is_dark() -> bool:
    hints = QGuiApplication.styleHints()
    if hasattr(hints, "colorScheme"):  # Qt 6.5+
        return hints.colorScheme() == Qt.ColorScheme.Dark
    return False


def build_palette(colors: dict) -> QPalette:
    role = QPalette.ColorRole
    palette = QPalette()
    for roles, name in (
        ((role.Window, role.AlternateBase), "page"),
        ((role.Base, role.Button, role.ToolTipBase), "field"),
        ((role.WindowText, role.Text, role.ButtonText, role.ToolTipText), "ink"),
        ((role.PlaceholderText,), "muted"),
        ((role.Highlight, role.Link), "accent"),
        ((role.HighlightedText,), "page"),
    ):
        for item in roles:
            palette.setColor(item, QColor(colors[name]))
    return palette


def apply_theme(app: QApplication, dark: bool | None = None) -> None:
    colors = DARK if (is_dark() if dark is None else dark) else LIGHT
    app.setPalette(build_palette(colors))
    app.setStyleSheet(
        STYLE.format(
            sign=SIGN,
            sign_field=SIGN_FIELD,
            sign_muted=SIGN_MUTED,
            lamp=LAMP,
            lamp_hover=LAMP_HOVER,
            on_lamp=ON_LAMP,
            **colors,
        )
    )


def install_theme(app: QApplication) -> None:
    """Style the app now and again whenever the system switches between light and dark."""
    app.setStyle("Fusion")
    apply_theme(app)
    hints = QGuiApplication.styleHints()
    if hasattr(hints, "colorSchemeChanged"):
        hints.colorSchemeChanged.connect(lambda _scheme: apply_theme(app))
