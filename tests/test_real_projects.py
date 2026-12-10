from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from luma.cli import compile_source
from luma.game import GameRuntime, MockBackend
from luma.interpreter import Interpreter
from luma.runtime import NativeFunction
from luma.server import LumaServerApp


ROOT = Path(__file__).resolve().parents[1]


class RealProjectValidationTests(unittest.TestCase):
    def test_file_processing_program_reads_transforms_and_writes_real_files(self):
        with tempfile.TemporaryDirectory(prefix="luma-files-") as directory:
            root = Path(directory)
            (root / "luma.toml").write_text(
                '[project]\nname = "file-check"\nversion = "1.0.0"\n',
                encoding="utf-8",
            )
            (root / "input.txt").write_text("LUMA is readable.\n", encoding="utf-8")
            source = '''import std.files
let content = std.files.read("input.txt")
std.files.write("output.txt", content.upper())
say content.length
'''
            main = root / "main.luma"
            main.write_text(source, encoding="utf-8")
            output = []
            Interpreter(output.append, source=source, filename=str(main)).run(
                compile_source(source, str(main))
            )
            self.assertEqual((root / "output.txt").read_text(encoding="utf-8"), "LUMA IS READABLE.\n")
            self.assertEqual(output, ["18"])

    def test_database_backed_rest_api_example_executes_real_requests(self):
        source_project = ROOT / "examples" / "server" / "rest-api"
        with tempfile.TemporaryDirectory(prefix="luma-rest-") as directory:
            project = Path(directory) / "rest-api"
            shutil.copytree(source_project, project)
            app = LumaServerApp(project)
            created = app.dispatch(
                "POST", "/users", {"Content-Type": "application/json"},
                json.dumps({"username": "Ada"}).encode("utf-8"),
            )
            self.assertEqual(created.status, 201)
            self.assertEqual(json.loads(created.body)["username"], "Ada")
            listed = app.dispatch("GET", "/users")
            self.assertEqual(listed.status, 200)
            self.assertEqual(json.loads(listed.body)["users"][0]["username"], "Ada")

    def test_top_down_game_example_initializes_and_updates_headlessly(self):
        from luma.lexer import lex
        from luma.parser import parse

        source_project = ROOT / "examples" / "games" / "top-down"
        with tempfile.TemporaryDirectory(prefix="luma-game-") as directory:
            project = Path(directory) / "top-down"
            shutil.copytree(source_project, project)
            main = project / "src" / "main.luma"
            source = main.read_text(encoding="utf-8")
            interpreter = Interpreter(source=source, filename=str(main))
            backend = MockBackend()
            runtime = GameRuntime(interpreter, project, backend=backend)
            # Avoid opening an interactive window; exercise setup and update deterministically.
            interpreter.globals.binding("run_game").value = NativeFunction(
                "run_game", lambda update: None, 1, 1
            )
            interpreter.run(parse(lex(source, str(main)), source, str(main)))
            self.assertIn("Village", runtime.scenes)
            self.assertIn("Cave", runtime.scenes)
            hero = next(obj for obj in runtime.scenes["Village"].objects if obj.name == "hero")
            runtime.keys = {"right"}
            runtime.tick(0.1, interpreter.globals.get("update"))
            self.assertAlmostEqual(hero.x, 115.0)
            self.assertFalse(backend.closed)


if __name__ == "__main__":
    unittest.main()
