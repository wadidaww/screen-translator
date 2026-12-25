from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QPainter, QPen
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.core.config_manager import ConfigManager
from src.core.languages import language_name, source_language_codes, target_language_codes
from src.ui.overlay_window import font_with_family
from src.ui.theme import SIGN

ENGINES = [
    ("hybrid", "Offline first, online fallback"),
    ("offline", "Offline only (Argos)"),
    ("online", "Online only (Google, free)"),
]


class SignComboBox(QComboBox):
    """Styled combo box that draws its own arrow, which Qt drops once the box is styled."""

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt API)
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        x, y = self.width() - 20, self.height() // 2
        painter.drawPolyline([QPoint(x - 5, y - 2), QPoint(x, y + 3), QPoint(x + 5, y - 2)])
        painter.end()


def _combo(codes, current: str) -> QComboBox:
    combo = SignComboBox()
    for code in codes:
        combo.addItem(f"{language_name(code)} ({code})", code)
    index = combo.findData(current)
    combo.setCurrentIndex(max(0, index))
    return combo


def _font_combo(current: str) -> QComboBox:
    combo = QComboBox()
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(24)
    combo.addItem("System default", "")
    for family in QFontDatabase.families():
        # "@" families are Windows' rotated variants for vertical text.
        if not family.startswith("@") and not QFontDatabase.isPrivateFamily(family):
            combo.addItem(family, family)
    if combo.findData(current) < 0:
        # Keep the choice when the font is missing, so saving does not silently drop it.
        combo.addItem(f"{current} (not installed)", current)
    combo.setCurrentIndex(combo.findData(current))
    return combo


def _title(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "title")
    return label


def _form(*rows) -> QFormLayout:
    form = QFormLayout()
    form.setHorizontalSpacing(16)
    form.setVerticalSpacing(10)
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    for label, field in rows:
        field.setMinimumHeight(30)
        name = QLabel(label)
        name.setMinimumHeight(30)
        name.setBuddy(field)
        form.addRow(name, field)
    return form


class CaptionLabel(QLabel):
    """Sample translation, drawn like the boxes the overlay paints over the screen."""

    def __init__(self, text: str):
        super().__init__(text)
        self.setContentsMargins(8, 5, 8, 5)
        self.background = QColor(SIGN)

    def set_opacity(self, opacity: float) -> None:
        self.background.setAlphaF(opacity)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt API)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.background)
        painter.drawRoundedRect(self.rect(), 3, 3)
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(self.font())
        painter.drawText(self.contentsRect(), int(Qt.AlignmentFlag.AlignVCenter), self.text())
        painter.end()


class MainWindow(QMainWindow):
    settings_saved = pyqtSignal()

    def __init__(self, config: ConfigManager):
        super().__init__()
        self.config = config
        self.setWindowTitle("OmniView Translator")

        self.source_lang = _combo(source_language_codes(), self.config.get("source_lang", "auto"))
        self.target_lang = _combo(target_language_codes(), self.config.get("target_lang", "en"))

        self.engine = QComboBox()
        for key, label in ENGINES:
            self.engine.addItem(label, key)
        self.engine.setCurrentIndex(
            max(0, self.engine.findData(self.config.get("translator_engine", "hybrid")))
        )

        self.font_family = _font_combo(str(self.config.get("font_family") or ""))
        self.font_preview = CaptionLabel("The door is locked.\nДверь закрыта. 门锁着。")

        self.font_size = QSpinBox()
        self.font_size.setRange(0, 48)
        self.font_size.setSpecialValueText("Fit to the original text")
        self.font_size.setSuffix(" px")
        self.font_size.setValue(int(self.config.get("font_size", 0)))

        self.opacity = QDoubleSpinBox()
        self.opacity.setRange(0.3, 1.0)
        self.opacity.setSingleStep(0.05)
        self.opacity.setValue(float(self.config.get("overlay_opacity", 1.0)))

        self.interval = QSpinBox()
        self.interval.setRange(200, 5000)
        self.interval.setSingleStep(100)
        self.interval.setSuffix(" ms")
        self.interval.setValue(int(self.config.get("refresh_interval_ms", 600)))

        self.floating = QCheckBox("Show the floating button")
        self.floating.setChecked(bool(self.config.get("show_floating_button", True)))

        hotkeys = self.config.get("hotkeys", {})
        self.hotkey_toggle = QLineEdit(hotkeys.get("toggle_translation", ""))
        self.hotkey_once = QLineEdit(hotkeys.get("translate_once", ""))
        self.hotkey_region = QLineEdit(hotkeys.get("select_region", ""))

        self.tesseract_cmd = QLineEdit(self.config.get("tesseract_cmd", ""))
        self.tesseract_cmd.setPlaceholderText("Found automatically")

        look = QVBoxLayout()
        look.setSpacing(12)
        look.addWidget(_title("How translations look"))
        look.addWidget(self._build_preview())
        look.addLayout(
            _form(
                ("Font", self.font_family),
                ("Size", self.font_size),
                ("Opacity", self.opacity),
            )
        )
        look.addStretch(1)

        work = QVBoxLayout()
        work.setSpacing(12)
        work.addWidget(_title("Translating"))
        work.addLayout(
            _form(
                ("Translator", self.engine),
                ("Check the screen every", self.interval),
                ("Tesseract location", self.tesseract_cmd),
            )
        )
        work.addWidget(self.floating)
        work.addSpacing(12)
        work.addWidget(_title("Keyboard shortcuts"))
        work.addLayout(
            _form(
                ("Start or stop", self.hotkey_toggle),
                ("Translate once", self.hotkey_once),
                ("Select an area", self.hotkey_region),
            )
        )
        work.addStretch(1)

        columns = QHBoxLayout()
        columns.setContentsMargins(8, 0, 8, 0)
        columns.setSpacing(40)
        columns.addLayout(look, 1)
        columns.addLayout(work, 1)

        save_btn = QPushButton("Save settings")
        save_btn.setProperty("role", "primary")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self.save_settings)

        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(24)
        layout.addWidget(self._build_sign())
        layout.addLayout(columns, 1)
        layout.addWidget(save_btn, 0, Qt.AlignmentFlag.AlignRight)
        self.setCentralWidget(container)
        self.resize(800, 560)

        for signal in (
            self.font_family.currentIndexChanged,
            self.font_size.valueChanged,
            self.opacity.valueChanged,
        ):
            signal.connect(self._update_font_preview)
        self.source_lang.currentIndexChanged.connect(self._update_swap)
        self._update_font_preview()
        self._update_swap()

    def _build_sign(self) -> QFrame:
        """The language pair, the setting people change most."""
        self.swap_button = QPushButton("Swap")
        self.swap_button.setToolTip("Swap the two languages")
        self.swap_button.clicked.connect(self._swap_languages)
        sign = QFrame()
        sign.setObjectName("sign")
        grid = QGridLayout(sign)
        grid.setContentsMargins(20, 16, 20, 20)
        grid.setHorizontalSpacing(16)
        for column, (text, combo) in (
            (0, ("Translate from", self.source_lang)),
            (2, ("Translate to", self.target_lang)),
        ):
            label = QLabel(text)
            label.setBuddy(combo)
            grid.addWidget(label, 0, column)
            grid.addWidget(combo, 1, column)
            grid.setColumnStretch(column, 1)
        grid.addWidget(self.swap_button, 1, 1)
        hint = QLabel(
            "For Japanese, Chinese or Korean, choose the language instead of Auto detect."
        )
        grid.addWidget(hint, 2, 0, 1, 3)
        return sign

    def _build_preview(self) -> QFrame:
        """The original text and, below it, the translation as it is painted on screen."""
        frame = QFrame()
        frame.setObjectName("preview")
        frame.setMinimumHeight(130)
        original = QLabel("La puerta está cerrada con llave.")
        original.setProperty("role", "muted")
        box = QVBoxLayout(frame)
        box.setContentsMargins(16, 12, 16, 16)
        box.addWidget(original)
        box.addWidget(self.font_preview, 0, Qt.AlignmentFlag.AlignLeft)
        box.addStretch(1)
        return frame

    def _update_swap(self) -> None:
        code = self.source_lang.currentData()
        self.swap_button.setEnabled(self.target_lang.findData(code) >= 0)

    def _swap_languages(self) -> None:
        source, target = self.source_lang.currentData(), self.target_lang.currentData()
        self.source_lang.setCurrentIndex(max(0, self.source_lang.findData(target)))
        self.target_lang.setCurrentIndex(self.target_lang.findData(source))

    def _update_font_preview(self) -> None:
        font = font_with_family(self.font(), self.font_family.currentData())
        font.setPixelSize(self.font_size.value() or 18)
        self.font_preview.setFont(font)
        self.font_preview.set_opacity(self.opacity.value())

    def save_settings(self) -> None:
        engine = self.engine.currentData()
        self.config.set("source_lang", self.source_lang.currentData())
        self.config.set("target_lang", self.target_lang.currentData())
        self.config.set("translator_engine", engine)
        self.config.set("use_online_fallback", engine != "offline")
        self.config.set("font_family", self.font_family.currentData())
        self.config.set("font_size", self.font_size.value())
        self.config.set("overlay_opacity", self.opacity.value())
        self.config.set("refresh_interval_ms", self.interval.value())
        self.config.set("show_floating_button", self.floating.isChecked())
        self.config.set("tesseract_cmd", self.tesseract_cmd.text().strip())
        self.config.set(
            "hotkeys",
            {
                "toggle_translation": self.hotkey_toggle.text().strip(),
                "translate_once": self.hotkey_once.text().strip(),
                "select_region": self.hotkey_region.text().strip(),
            },
        )
        self.settings_saved.emit()
        self.hide()
