from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "package_portable.py"
SPEC = importlib.util.spec_from_file_location("luma_package_portable", SCRIPT)
assert SPEC and SPEC.loader
PACKAGER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACKAGER)


class PortablePackagerSafetyTests(unittest.TestCase):
    def test_refuses_nonempty_output_directory_without_deleting_contents(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "existing-package"
            output.mkdir()
            marker = output / "user-data.txt"
            marker.write_text("keep this file", encoding="utf-8")
            with patch("sys.argv", ["package_portable.py", "--output-dir", str(output)]):
                with self.assertRaises(SystemExit):
                    PACKAGER.main()
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep this file")

    def test_refuses_repository_root_as_output(self):
        with patch("sys.argv", ["package_portable.py", "--output-dir", str(PACKAGER.ROOT)]):
            with self.assertRaises(SystemExit):
                PACKAGER.main()


if __name__ == "__main__":
    unittest.main()
