import unittest
from luma.cli import compile_source
from luma.interpreter import Interpreter
from luma.errors import RuntimeLumaError

class LanguageTests(unittest.TestCase):
    def run_luma(self, source):
        output = []
        Interpreter(output.append).run(compile_source(source))
        return output

    def test_variables_and_output(self):
        self.assertEqual(self.run_luma("let x = 4\nsay x + 3"), [7])

    def test_interpolation(self):
        self.assertEqual(self.run_luma('let name = "LUMA"\nsay "Hi, {name}"'), ["Hi, LUMA"])

    def test_precedence(self):
        self.assertEqual(self.run_luma("say 2 + 3 * 4"), [14])

    def test_condition(self):
        source = 'if true\n    say "yes"\notherwise\n    say "no"\nend'
        self.assertEqual(self.run_luma(source), ["yes"])

    def test_function(self):
        source = "function add(a, b)\n return a + b\nend\nsay add(2, 5)"
        self.assertEqual(self.run_luma(source), [7])

    def test_repeat(self):
        self.assertEqual(self.run_luma('repeat 3 times\n say "x"\nend'), ["x", "x", "x"])

    def test_undefined_name(self):
        with self.assertRaises(RuntimeLumaError):
            self.run_luma("say missing")

    def test_division_by_zero(self):
        with self.assertRaises(RuntimeLumaError):
            self.run_luma("say 1 / 0")

if __name__ == "__main__":
    unittest.main()
