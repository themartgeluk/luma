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
