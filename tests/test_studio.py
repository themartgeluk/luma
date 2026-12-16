import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from luma import __version__
from luma.studio import Settings, config_dir, APP_VERSION, bundled_resources_dir, default_luma_executable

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
        self.assertEqual(APP_VERSION,__version__)

    def test_development_runtime_uses_path_command(self):
        self.assertEqual(default_luma_executable(),"luma")

    def test_resources_are_not_assumed_outside_frozen_macos_app(self):
        self.assertIsNone(bundled_resources_dir())

if __name__=="__main__":unittest.main()
