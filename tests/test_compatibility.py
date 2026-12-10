"""Cross-backend contract tests for the currently supported scalar subset.

The native backend is intentionally narrower than the interpreter. This suite only
uses constructs that the scalar C backend currently accepts.
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from luma.compiler import compile_file
from luma.cli import compile_source
from luma.interpreter import Interpreter


SOURCE = """let value = 2 + 3 * 4
say value
if value > 10
    say "ok"
end
repeat 2 times
    say true
end
"""


class CompatibilityTests(unittest.TestCase):
    def test_interpreter_output_is_deterministic(self):
        output = []
        Interpreter(output.append, source=SOURCE, filename="compat.luma").run(
            compile_source(SOURCE, "compat.luma")
        )
        self.assertEqual(output, ["14", "ok", "true", "true"])

    @unittest.skipUnless(
        shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),
        "C11 compiler unavailable",
    )
    def test_debug_and_release_native_match_interpreter(self):
        expected = []
        Interpreter(expected.append, source=SOURCE, filename="compat.luma").run(
            compile_source(SOURCE, "compat.luma")
        )
        with tempfile.TemporaryDirectory(prefix="luma-compat-") as directory:
            root = Path(directory)
            source = root / "main.luma"
            source.write_text(SOURCE, encoding="utf-8")
            for mode in ("debug", "release"):
                executable = root / ("program.exe" if __import__("os").name == "nt" else "program")
                compile_file(source, executable, mode=mode)
                result = subprocess.run(
                    [str(executable)], capture_output=True, text=True, timeout=10, check=False
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), expected, mode)


if __name__ == "__main__":
    unittest.main()
