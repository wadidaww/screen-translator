"""Window that lists the last translated text so it can be read and copied."""

from __future__ import annotations

from typing import Sequence

from PyQt6.QtCore import QRect, QSize, Qt
from PyQt6.QtGui import QFont, QFontMetrics, QGuiApplication, QPalette
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from src.translation.ocr_engine import TextBlock
from src.ui.overlay_window import font_with_family

ENTRY_ROLE = int(Qt.ItemDataRole.UserRole) + 1
WRAP = int(Qt.TextFlag.TextWordWrap)


def format_blocks(blocks: Sequence[TextBlock], include_original: bool = False) -> str:
    """Plain text for the clipboard: translations only, or original followed by translation."""
    parts = []
    for block in blocks:
        translated = (block.translated or "").strip()
        if not translated:
            continue
        if include_original:
            parts.append(f"{block.text.strip()}\n→ {translated}")
        else:
            parts.append(translated)
    return "\n\n".join(parts)


class EntryDelegate(QStyledItemDelegate):
    """Draws one entry: the original in small muted text, the translation large below it."""

    MARGIN_X, MARGIN_Y, GAP = 16, 12, 4

    def _layout(self, option, index):
        block = index.data(ENTRY_ROLE)
        small = QFont(option.widget.window().font())
        large = QFont(option.font)
        large.setPixelSize(18)
        width = option.widget.viewport().width() - 2 * self.MARGIN_X
        parts = []
        for font, text in ((small, block.text.strip()), (large, block.translated.strip())):
            box = QFontMetrics(font).boundingRect(QRect(0, 0, width, 100000), WRAP, text)
            parts.append((font, text, box.height()))
        return width, parts

    def sizeHint(self, option, index):  # noqa: N802
        if index.data(ENTRY_ROLE) is None:
            return super().sizeHint(option, index)
        width, parts = self._layout(option, index)
        height = sum(part[2] for part in parts) + self.GAP + 2 * self.MARGIN_Y
        return QSize(width, height)

    def paint(self, painter, option, index):
        if index.data(ENTRY_ROLE) is None:
            super().paint(painter, option, index)
            return
        palette = option.palette
        hot = QStyle.StateFlag.State_MouseOver | QStyle.StateFlag.State_Selected
        painter.save()
        if option.state & hot:
            painter.fillRect(option.rect, palette.color(QPalette.ColorRole.Base))
        width, (original, translated) = self._layout(option, index)
        x, y = option.rect.x() + self.MARGIN_X, option.rect.y() + self.MARGIN_Y
        for (font, text, height), role in (
            (original, QPalette.ColorRole.PlaceholderText),
            (translated, QPalette.ColorRole.Text),
        ):
            painter.setFont(font)
            painter.setPen(palette.color(role))
            painter.drawText(QRect(x, y, width, height), WRAP, text)
            y += height + self.GAP
        painter.restore()


class TextPanel(QWidget):
    """Read and copy what is currently painted over the screen.

    Click an entry to copy its translation; double-click copies the original text.
    """

    def __init__(self, font_family: str = ""):
        super().__init__()
        self.setWindowTitle("Translated text - OmniView")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.resize(460, 520)
        self.blocks: list[TextBlock] = []

        self.list = QListWidget()
        self.list.setWordWrap(True)
        self.set_font_family(font_family)
        self.list.setItemDelegate(EntryDelegate(self.list))
        self.list.setMouseTracking(True)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.list.itemClicked.connect(lambda item: self._copy_item(item, original=False))
        self.list.itemDoubleClicked.connect(lambda item: self._copy_item(item, original=True))

        self.status = QLabel(
            "Click a line to copy its translation. Double-click to copy the original."
        )
        self.status.setWordWrap(True)
        self.status.setProperty("role", "muted")

        copy_all = QPushButton("Copy all translations")
        copy_all.setProperty("role", "primary")
        copy_all.clicked.connect(lambda: self._copy(format_blocks(self.blocks), "Translations"))
        copy_both = QPushButton("Copy originals and translations")
        copy_both.clicked.connect(
            lambda: self._copy(format_blocks(self.blocks, include_original=True), "Both")
        )
        buttons = QHBoxLayout()
        buttons.addWidget(copy_all)
        buttons.addWidget(copy_both)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.addWidget(self.list, 1)
        footer = QVBoxLayout()
        footer.setContentsMargins(16, 8, 16, 16)
        footer.setSpacing(12)
        footer.addWidget(self.status)
        footer.addLayout(buttons)
        layout.addLayout(footer)

    def set_font_family(self, family: str) -> None:
        self.list.setFont(font_with_family(self.font(), family))

    def set_blocks(self, blocks: Sequence[TextBlock]) -> None:
        self.blocks = [b for b in blocks if (b.translated or "").strip()]
        self.list.clear()
        if not self.blocks:
            self.list.addItem("Nothing translated yet. Start translating first.")
            return
        for index, block in enumerate(self.blocks):
            item = QListWidgetItem(f"{block.translated.strip()}\n    {block.text.strip()}")
            item.setData(Qt.ItemDataRole.UserRole, index)
            item.setData(ENTRY_ROLE, block)
            item.setToolTip(block.text)
            self.list.addItem(item)

    def _copy_item(self, item: QListWidgetItem, original: bool) -> None:
        index = item.data(Qt.ItemDataRole.UserRole)
        if index is None:
            return
        block = self.blocks[index]
        self._copy(
            block.text if original else block.translated, "Original" if original else "Translation"
        )

    def _copy(self, text: str, what: str) -> None:
        if not text:
            return
        QGuiApplication.clipboard().setText(text)
        self.status.setText(f"{what} copied to the clipboard.")
