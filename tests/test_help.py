import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import FEEDBACK_URL
from app.utils.preferences import load_settings, save_settings
from app.views.settings_view import SettingsView
from PyQt6.QtCore import QUrl


class HelpTests(unittest.TestCase):
    def test_existing_preferences_gain_tour_once(self):
        with tempfile.TemporaryDirectory() as folder, patch(
            "app.utils.paths.app_data_dir", return_value=Path(folder)
        ):
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps({"theme": "light", "calendar_weeks": 3}))
            settings = load_settings()
            self.assertFalse(settings["tutorial_seen"])
            settings["tutorial_seen"] = True
            save_settings(settings)
            restored = load_settings()
            self.assertTrue(restored["tutorial_seen"])
            self.assertEqual(restored["theme"], "light")
            self.assertEqual(restored["calendar_weeks"], 3)

    def test_feedback_uses_fixed_url(self):
        with patch("app.views.settings_view.QDesktopServices.openUrl", return_value=True) as opened:
            SettingsView._open_form(None)
            opened.assert_called_once_with(QUrl(FEEDBACK_URL))
