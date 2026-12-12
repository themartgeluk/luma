import tempfile
import unittest
from pathlib import Path

from luma.compiler import CompileError, compile_file


class Phase25NativeFailClosedTests(unittest.TestCase):
    def test_interpreter_only_constructs_are_rejected_by_native_compiler(self):
        programs = {
            "struct": "struct Point\n    x: Number\nend\n",
            "enum": "enum Status\n    ready\nend\n",
            "match": (
                "enum Status\n    ready\n    done\nend\n"
                "let status = Status.ready\n"
                "match status\n"
                "    case Status.ready\n        say \"ready\"\n"
                "    case Status.done\n        say \"done\"\n"
                "end\n"
            ),
            "try-catch": (
                "try\n    throw \"problem\"\n"
                "catch error\n    say error.message\nend\n"
            ),
        }
        with tempfile.TemporaryDirectory() as temp:
            for name, source in programs.items():
                with self.subTest(feature=name):
                    path = Path(temp) / f"{name}.luma"
                    path.write_text(source, encoding="utf-8")
                    with self.assertRaises(CompileError):
                        compile_file(path, Path(temp) / name)


if __name__ == "__main__":
    unittest.main()
