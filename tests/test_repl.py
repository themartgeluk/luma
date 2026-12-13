from __future__ import annotations

import unittest

from luma.repl import run_repl


class ReplTests(unittest.TestCase):
    def run_lines(self, lines):
        iterator = iter(lines)
        output = []
        prompts = []

        def read(prompt):
            prompts.append(prompt)
            return next(iterator)

        status = run_repl(read, output.append)
        return status, output, prompts

    def test_persistent_variables_functions_and_expression_results(self):
        status, output, prompts = self.run_lines([
            'let name = "Mart"',
            'name',
            'say "Hello, {name}"',
            'function greet(person)',
            '    return "Welcome, {person}"',
            'end',
            'greet(name)',
            ':quit',
        ])
        self.assertEqual(status, 0)
        self.assertIn("Mart", output)
        self.assertIn("Hello, Mart", output)
        self.assertIn("Welcome, Mart", output)
        self.assertEqual(prompts[3:6], ["luma> ", "...> ", "...> "])
        self.assertEqual(output[-1], "Goodbye!")

    def test_help_clear_and_blank_lines(self):
        status, output, _ = self.run_lines(["", ":help", ":clear", ":quit"])
        self.assertEqual(status, 0)
        self.assertTrue(any("Variables persist" in str(line) for line in output))
        self.assertEqual(output[-1], "Goodbye!")

    def test_runtime_errors_do_not_end_session(self):
        status, output, _ = self.run_lines(["missing_value", 'say "still running"', ":quit"])
        self.assertEqual(status, 0)
        self.assertTrue(any("Undefined variable" in str(line) for line in output))
        self.assertIn("still running", output)

    def test_eof_exits_cleanly(self):
        output = []
        def eof(prompt):
            raise EOFError
        status = run_repl(eof, output.append)
        self.assertEqual(status, 0)
        self.assertEqual(output[-1], "Goodbye!")

    def test_incomplete_block_is_cancelled_on_interrupt(self):
        lines = iter(["if true", 'say "unfinished"'])
        output = []
        def read(prompt):
            try:
                return next(lines)
            except StopIteration:
                raise KeyboardInterrupt
        status = run_repl(read, output.append, banner=False)
        self.assertEqual(status, 0)
        self.assertIn("Input cancelled.", output)
        self.assertEqual(output[-1], "Goodbye!")


if __name__ == "__main__":
    unittest.main()
