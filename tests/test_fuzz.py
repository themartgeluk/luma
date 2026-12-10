"""Deterministic, bounded robustness tests for untrusted language inputs.

These are reproducible fuzz-smoke tests, not a substitute for coverage-guided fuzzing.
"""
import json
import random
import string
import unittest

from luma.errors import LumaError
from luma.lexer import lex
from luma.parser import parse
from luma.package_manager import LPMError, safe_relative
from luma.compiler import CBackend
from luma.interpreter import Interpreter
from luma.ir import lower_program, optimize


class DeterministicFuzzTests(unittest.TestCase):
    SEED = 0x4C554D41

    def test_lexer_and_parser_do_not_leak_internal_exceptions(self):
        rng = random.Random(self.SEED)
        alphabet = string.ascii_letters + string.digits + "_{}[]()'\\" + "\n\t +-*/=<>!.,:@#$%^&|"
        for index in range(350):
            source = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 257)))
            try:
                tokens = lex(source, f"<fuzz-{index}>")
                program = parse(tokens, source, f"<fuzz-{index}>")
                self.assertIsNotNone(program)
            except LumaError:
                pass

    def test_generated_ast_ir_compiler_and_runtime_cases(self):
        rng = random.Random(self.SEED + 3)
        for index in range(120):
            terms = [str(rng.randrange(1, 10)) for _ in range(rng.randrange(2, 7))]
            operators = [rng.choice(["+", "-", "*"]) for _ in range(len(terms) - 1)]
            expression = terms[0]
            for operator, term in zip(operators, terms[1:]):
                expression += f" {operator} {term}"
            source = f"say {expression}"
            program = parse(lex(source, f"<generated-{index}>"), source, f"<generated-{index}>")
            module = optimize(lower_program(program))
            generated_c = CBackend(module).generate()
            self.assertIn("int main(void)", generated_c)
            output = []
            Interpreter(output.append, source=source, filename=f"<generated-{index}>").run(program)
            self.assertEqual(len(output), 1)

    def test_path_validator_handles_adversarial_path_strings(self):
        rng = random.Random(self.SEED + 1)
        alphabet = string.ascii_letters + string.digits + "./\\:-_%"
        for _ in range(500):
            value = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 96)))
            try:
                path = safe_relative(value)
                self.assertFalse(path.is_absolute())
                self.assertNotIn("..", path.parts)
            except LPMError:
                pass

    def test_json_decoder_handles_bounded_malformed_inputs(self):
        rng = random.Random(self.SEED + 2)
        alphabet = string.ascii_letters + string.digits + "{}[]:,\\" + '"'
        for _ in range(300):
            value = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 192)))
            try:
                json.loads(value)
            except json.JSONDecodeError:
                pass


if __name__ == "__main__":
    unittest.main()
