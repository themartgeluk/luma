import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from luma.studio import Settings, config_dir, APP_VERSION

class StudioCoreTests(unittest.TestCase):
    def test_settings_round_trip_and_recent_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("luma.studio.config_dir",return_value=Path(tmp)):
                settings=Settings();settings.remember(Path(tmp)/"project-a")
                settings.remember(Path(tmp)/"project-b")
                loaded=json.loads((Path(tmp)/"settings.json").read_text())
                self.assertEqual(len(loaded["recent"]),2)
                self.assertEqual(loaded["recent"][0],str((Path(tmp)/"project-b").resolve()))
    def test_default_configuration(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("luma.studio.config_dir",return_value=Path(tmp)):
                s=Settings()
                self.assertEqual(s.data["theme"],"dark")
                self.assertEqual(s.data["font_size"],13)
    def test_version(self):
        self.assertEqual(APP_VERSION,"1.0.0")

if __name__=="__main__":unittest.main()
