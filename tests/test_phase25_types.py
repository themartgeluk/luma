import unittest

from luma.cli import compile_source
from luma.errors import TypeCheckError
from luma.interpreter import Interpreter
from luma.type_checker import check_program


class Phase25StaticTypeTests(unittest.TestCase):
    def checked(self, source):
        program = compile_source(source, "phase25-types.luma")
        check_program(program, filename="phase25-types.luma", source=source)
        return program

    def test_annotated_variables_and_generic_lists_preserve_runtime_behavior(self):
        source = (
            'let username: Text = "LUMA"\n'
            'let age: Number = 16\n'
            'let scores: List<Number> = [10, 20]\n'
            'say username\n'
            'say scores.length\n'
        )
        output = []
        Interpreter(output.append, source=source, filename="phase25-types.luma").run(self.checked(source))
        self.assertEqual(output, ["LUMA", "2"])

    def test_optional_and_union_annotations(self):
        self.checked('let maybe: Number? = nil\nlet choice: Number | Text = "ready"\n')

    def test_rejects_annotation_mismatch(self):
        with self.assertRaises(TypeCheckError):
            self.checked('let age: Number = "sixteen"\n')

    def test_operator_contracts_match_interpreter(self):
        for source in (
            'let values = [1, 2]\\nlet result = values - 1\\n',
            'let values = [1, 2]\\nlet result = values + "text"\\n',
            'let left = { value: 1 }\\nlet right = { value: 2 }\\nlet result = left + right\\n',
            'let result = 1 < "two"\\n',
        ):
            with self.subTest(source=source), self.assertRaises(TypeCheckError):
                self.checked(source)

    def test_list_concatenation_remains_supported(self):
        self.checked('let values = [1, 2]\\nlet more = [3, 4]\\nlet combined = values + more\\n')

    def test_rejects_incompatible_assignment(self):
        with self.assertRaises(TypeCheckError):
            self.checked('let count: Number = 1\nset count = "many"\n')

    def test_typed_function_signature_and_return_contract(self):
        source = (
            'function double(value: Number) -> Number\n'
            '    return value * 2\n'
            'end\n'
            'say double(21)\n'
        )
        output = []
        Interpreter(output.append, source=source, filename="phase25-types.luma").run(self.checked(source))
        self.assertEqual(output, ["42"])

    def test_rejects_wrong_function_argument_and_return(self):
        bad_argument = (
            'function double(value: Number) -> Number\n'
            '    return value * 2\n'
            'end\n'
            'say double("two")\n'
        )
        with self.assertRaises(TypeCheckError):
            self.checked(bad_argument)
        bad_return = (
            'function count() -> Number\n'
            '    return "not a number"\n'
            'end\n'
        )
        with self.assertRaises(TypeCheckError):
            self.checked(bad_return)

    def test_unannotated_programs_remain_valid(self):
        source = (
            'let value = 4\n'
            'function add(left, right = 2)\n'
            '    return left + right\n'
            'end\n'
            'say add(value)\n'
        )
        output = []
        Interpreter(output.append, source=source, filename="phase25-types.luma").run(self.checked(source))
        self.assertEqual(output, ["6"])

    def test_duplicate_top_level_functions_are_rejected(self):
        source = '''function value() -> Number
    return 1
end
function value() -> Number
    return 2
end
'''
        with self.assertRaisesRegex(TypeCheckError, "declared more than once"):
            self.checked(source)

    def test_top_level_function_and_variable_name_collision_is_rejected(self):
        source = '''function value() -> Number
    return 1
end
let value = 2
'''
        with self.assertRaisesRegex(TypeCheckError, "declared more than once"):
            self.checked(source)

    def test_exported_typed_function_is_registered_before_call_check(self):
        source = '''export function double(value: Number) -> Number
    return value * 2
end
say double("two")
'''
        with self.assertRaises(TypeCheckError):
            self.checked(source)

    def test_exported_typed_function_executes(self):
        source = '''export function double(value: Number) -> Number
    return value * 2
end
say double(21)
'''
        output = []
        Interpreter(output.append, source=source, filename="phase25-types.luma").run(self.checked(source))
        self.assertEqual(output, ["42"])

    def test_cli_check_runs_static_checker(self):
        import contextlib
        import io
        import tempfile
        from pathlib import Path
        from luma.cli import main

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid.luma"
            path.write_text('let age: Number = "sixteen"\n', encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                status = main(["check", str(path)])
        self.assertEqual(status, 1)
        self.assertIn("Type error", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
