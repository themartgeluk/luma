import unittest

from luma.cli import compile_source
from luma.errors import TypeCheckError, ParseError, RuntimeLumaError
from luma.interpreter import Interpreter
from luma.type_checker import check_program


class StructAndEnumTests(unittest.TestCase):
    def execute(self, source):
        output=[]
        program=compile_source(source,"data-types.luma")
        check_program(program,filename="data-types.luma",source=source)
        Interpreter(output.append,source=source,filename="data-types.luma").run(program)
        return output

    def test_throw_is_caught_and_finally_always_runs(self):
        source='''try
    throw "boom"
catch error
    say error.message
finally
    say "finished"
end
'''
        self.assertEqual(self.execute(source),["boom","finished"])

    def test_runtime_errors_are_caught_as_structured_values(self):
        source='''try
    say 1 / 0
catch error
    say error.kind
    say error.message
finally
    say "cleanup"
end
'''
        output=self.execute(source)
        self.assertEqual(output[0],"RuntimeError")
        self.assertIn("division by zero",output[1].lower())
        self.assertEqual(output[2],"cleanup")

    def test_empty_catch_still_handles_thrown_values(self):
        source='''try
    throw "ignored"
catch error
finally
    say "finished"
end
'''
        self.assertEqual(self.execute(source),["finished"])

    def test_finally_runs_when_runtime_error_propagates_without_catch(self):
        source = '''try
    say 1 / 0
finally
    say "cleanup"
end
'''
        output = []
        program = compile_source(source, "data-types.luma")
        check_program(program, filename="data-types.luma", source=source)
        with self.assertRaises(RuntimeLumaError):
            Interpreter(output.append, source=source, filename="data-types.luma").run(program)
        self.assertEqual(output, ["cleanup"])

    def test_empty_catch_handles_runtime_errors(self):
        source = '''try
    say 1 / 0
catch error
finally
    say "finished"
end
'''
        self.assertEqual(self.execute(source), ["finished"])

    def test_finally_runs_after_successful_try(self):
        source='''try
    say "body"
finally
    say "finished"
end
'''
        self.assertEqual(self.execute(source),["body","finished"])

    def test_uncaught_throw_has_source_context(self):
        source='''throw "not handled"
'''
        with self.assertRaisesRegex(RuntimeLumaError,"Uncaught error: not handled"):
            self.execute(source)

    def test_native_compiler_rejects_structured_error_handling(self):
        from luma.compiler import compile_file, CompileError
        from pathlib import Path
        import tempfile
        source='''try
    throw "boom"
catch error
    say error.message
end
'''
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"errors.luma"
            path.write_text(source,encoding="utf-8")
            with self.assertRaisesRegex(CompileError,"structured error-handling"):
                compile_file(path)

    def test_interfaces_validate_multiple_struct_conformances(self):
        source='''interface Drawable
    function draw()
    end
end
interface Named
    function label() -> Text
    end
end
struct Widget implements Drawable, Named
    name: Text
    function draw()
        say self.name
    end
    function label() -> Text
        return self.name
    end
end
let widget = Widget(name = "LUMA")
widget.draw()
say widget.label()
'''
        self.assertEqual(self.execute(source),["LUMA","LUMA"])

    def test_interface_missing_method_is_rejected(self):
        source='''interface Drawable
    function draw()
    end
end
struct Empty implements Drawable
    value: Number
end
'''
        with self.assertRaisesRegex(TypeCheckError,"does not implement 'Drawable.draw'"):
            check_program(compile_source(source,"data-types.luma"),filename="data-types.luma",source=source)

    def test_interface_method_signature_must_match(self):
        source='''interface Labelled
    function label(prefix: Text) -> Text
    end
end
struct Item implements Labelled
    value: Text
    function label(prefix: Number) -> Text
        return self.value
    end
end
'''
        with self.assertRaisesRegex(TypeCheckError,"does not match parameter"):
            check_program(compile_source(source,"data-types.luma"),filename="data-types.luma",source=source)

    def test_unknown_interface_is_rejected(self):
        source='''struct Item implements Missing
    value: Number
end
'''
        with self.assertRaisesRegex(TypeCheckError,"unknown interface"):
            check_program(compile_source(source,"data-types.luma"),filename="data-types.luma",source=source)

    def test_struct_methods_use_implicit_self_and_defaults(self):
        source='''struct Counter
    value: Number
    function add(amount: Number = 1) -> Number
        set self.value += amount
        return self.value
    end
end
let counter = Counter(value = 2)
say counter.add()
say counter.add(3)
'''
        self.assertEqual(self.execute(source),["3","6"])

    def test_struct_method_argument_types_are_checked(self):
        source='''struct Counter
    value: Number
    function add(amount: Number) -> Number
        set self.value += amount
        return self.value
    end
end
let counter = Counter(value = 2)
say counter.add("three")
'''
        with self.assertRaises(TypeCheckError):
            check_program(compile_source(source,"data-types.luma"),filename="data-types.luma",source=source)

    def test_struct_constructor_and_fields(self):
        source='''struct User
    name: Text
    age: Number
end
let user = User(name = "Mart", age = 16)
say user.name
say user.age
'''
        self.assertEqual(self.execute(source),["Mart","16"])

    def test_struct_positional_constructor(self):
        source='''struct Point
    x: Number
    y: Number
end
let point = Point(3, 4)
say point.x
'''
        self.assertEqual(self.execute(source),["3"])

    def test_struct_field_assignment(self):
        source='''struct Counter
    value: Number
end
let counter = Counter(value = 1)
set counter.value = 2
say counter.value
'''
        self.assertEqual(self.execute(source),["2"])

    def test_struct_type_mismatch_is_rejected(self):
        source='''struct User
    name: Text
    age: Number
end
let user = User(name = "Mart", age = "sixteen")
'''
        with self.assertRaises(TypeCheckError):
            check_program(compile_source(source),filename="data-types.luma",source=source)

    def test_struct_unknown_and_missing_fields_are_rejected(self):
        for call in ['User(name = "Mart", years = 16)','User(name = "Mart")']:
            source=f'''struct User
    name: Text
    age: Number
end
let user = {call}
'''
            with self.assertRaises(TypeCheckError):
                check_program(compile_source(source),filename="data-types.luma",source=source)

    def test_struct_field_assignment_type_is_checked(self):
        source='''struct Counter
    value: Number
end
let counter = Counter(value = 1)
set counter.value = "two"
'''
        with self.assertRaises(TypeCheckError):
            check_program(compile_source(source),filename="data-types.luma",source=source)

    def test_enum_values_and_comparison(self):
        source='''enum Status
    waiting
    running
    completed
end
let current = Status.running
say current
say current == Status.running
say current == Status.completed
'''
        self.assertEqual(self.execute(source),["Status.running","true","false"])

    def test_unknown_enum_variant_is_rejected(self):
        source='''enum Status
    waiting
    running
end
let current = Status.failed
'''
        with self.assertRaises(TypeCheckError):
            check_program(compile_source(source),filename="data-types.luma",source=source)

    def test_duplicate_enum_variant_is_syntax_error(self):
        source='''enum Status
    waiting
    waiting
end
'''
        with self.assertRaises(ParseError):
            compile_source(source)

    def test_exhaustive_enum_match(self):
        source='''enum Status
    waiting
    running
    completed
end
let current = Status.running
match current
    case Status.waiting
        say "Waiting"
    case Status.running
        say "Running"
    case Status.completed
        say "Done"
end
'''
        self.assertEqual(self.execute(source),["Running"])

    def test_non_exhaustive_enum_match_is_rejected(self):
        source='''enum Status
    waiting
    running
    completed
end
let current = Status.running
match current
    case Status.waiting
        say "Waiting"
    case Status.running
        say "Running"
end
'''
        with self.assertRaisesRegex(TypeCheckError,"Non-exhaustive match"):
            check_program(compile_source(source),filename="data-types.luma",source=source)

    def test_match_wildcard_and_literal_patterns(self):
        source='''let amount = 2
match amount
    case 1
        say "one"
    case 2
        say "two"
    case _
        say "other"
end
'''
        self.assertEqual(self.execute(source),["two"])

    def test_match_otherwise_fallback(self):
        source='''enum Status
    waiting
    running
end
let current = Status.running
match current
    case Status.waiting
        say "Waiting"
    otherwise
        say "Other"
end
'''
        self.assertEqual(self.execute(source),["Other"])

    def test_native_compiler_rejects_match_explicitly(self):
        from luma.compiler import compile_file, CompileError
        from pathlib import Path
        import tempfile
        source='''let value = 2
match value
    case 2
        say "two"
    otherwise
        say "other"
end
'''
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"main.luma"
            path.write_text(source,encoding="utf-8")
            with self.assertRaisesRegex(CompileError,"not yet supported"):
                compile_file(path)

    def test_native_compiler_rejects_structures_explicitly(self):
        from luma.compiler import compile_file, CompileError
        from pathlib import Path
        import tempfile
        source='''struct Point
    x: Number
end
let point = Point(x = 1)
'''
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"main.luma"
            path.write_text(source,encoding="utf-8")
            with self.assertRaisesRegex(CompileError,"not yet supported"):
                compile_file(path)

    def test_struct_methods_accept_named_arguments(self):
        source = '''struct Counter
    value: Number
    function add(amount: Number, scale: Number = 1) -> Number
        set self.value += amount * scale
        return self.value
    end
end
let counter = Counter(value = 2)
say counter.add(scale = 3, amount = 4)
'''
        self.assertEqual(self.execute(source), ["14"])

    def test_finally_runs_when_function_returns(self):
        source = '''function value()
    try
        return 42
    finally
        say "cleanup"
    end
end
say value()
'''
        self.assertEqual(self.execute(source), ["cleanup", "42"])

    def test_duplicate_named_struct_method_arguments_are_rejected(self):
        source = '''struct Counter
    value: Number
    function add(amount: Number) -> Number
        set self.value += amount
        return self.value
    end
end
let counter = Counter(value = 1)
say counter.add(amount = 2, amount = 3)
'''
        with self.assertRaises(TypeCheckError):
            self.execute(source)


if __name__ == "__main__":
    unittest.main()
