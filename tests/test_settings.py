import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.core.config_manager import ConfigManager  # noqa: E402

try:
    from PyQt6.QtCore import QRect
    from PyQt6.QtGui import QColor, QFontDatabase
    from PyQt6.QtWidgets import QApplication

    from src.ui.main_window import MainWindow
    from src.ui.overlay_window import OverlayItem, OverlayWindow
except ImportError:  # pragma: no cover - Qt missing in some environments
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 not available")
class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        ConfigManager.reset_instance()
        self.addCleanup(ConfigManager.reset_instance)
        self.config = ConfigManager(str(Path(self.temp.name) / "settings.json"))

    def test_default_is_the_system_font(self):
        window = MainWindow(self.config)
        self.assertEqual(window.font_family.currentText(), "System default")
        window.save_settings()
        self.assertEqual(self.config.get("font_family"), "")

    def test_chosen_font_is_previewed_and_survives_a_restart(self):
        window = MainWindow(self.config)
        if window.font_family.count() < 2:
            self.skipTest("no fonts installed")
        window.font_family.setCurrentIndex(1)
        family = window.font_family.currentData()
        self.assertEqual(window.font_preview.font().family(), family)
        window.save_settings()

        ConfigManager.reset_instance()
        reloaded = ConfigManager(str(self.config.config_path))
        reopened = MainWindow(reloaded)
        self.assertEqual(reopened.font_family.currentData(), family)

    def test_missing_font_is_kept(self):
        self.config.set("font_family", "No Such Font")
        window = MainWindow(self.config)
        self.assertEqual(window.font_family.currentText(), "No Such Font (not installed)")
        window.save_settings()
        self.assertEqual(self.config.get("font_family"), "No Such Font")

    def test_overlay_paints_with_the_chosen_font(self):
        fixed = [f for f in QFontDatabase.families() if QFontDatabase.isFixedPitch(f)]
        if not fixed:
            self.skipTest("no fixed-pitch font installed")
        self.assertNotEqual(self._paint(""), self._paint(fixed[0]))

    def test_swap_exchanges_languages(self):
        self.config.set("source_lang", "ja")
        window = MainWindow(self.config)
        window.swap_button.click()
        self.assertEqual(window.source_lang.currentData(), "en")
        self.assertEqual(window.target_lang.currentData(), "ja")

    def test_auto_detect_cannot_be_swapped(self):
        window = MainWindow(self.config)
        self.assertFalse(window.swap_button.isEnabled())

    def _paint(self, family: str):
        overlay = OverlayWindow(font_size=20, font_family=family)
        overlay.resize(300, 60)
        overlay.set_items(
            [OverlayItem(QRect(5, 5, 290, 50), "illiwim WAVE", QColor("black"), QColor("white"))]
        )
        return overlay.grab().toImage()


if __name__ == "__main__":
    unittest.main()
