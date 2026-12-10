import unittest

from luma.cli import compile_source
from luma.errors import TypeCheckError
from luma.interpreter import Interpreter
from luma.type_checker import check_program


class AdvancedTypeTests(unittest.TestCase):
    def checked(self, source):
        program=compile_source(source,"advanced.luma")
        check_program(program,filename="advanced.luma",source=source)
        return program

    def test_annotated_variables_and_inference(self):
        source='let username: Text = "Mart"\nlet age: Number = 16\nlet scores: List<Number> = [10, 20]\nsay username\nsay scores.length'
        output=[]
        Interpreter(output.append,source=source,filename="advanced.luma").run(self.checked(source))
        self.assertEqual(output,["Mart","2"])

    def test_optional_and_union_types(self):
        self.checked('let maybe: Number? = nil\nlet choice: Number | Text = "ready"')

    def test_rejects_annotation_mismatch(self):
        with self.assertRaises(TypeCheckError):
            self.checked('let age: Number = "sixteen"')

    def test_rejects_incompatible_assignment(self):
        with self.assertRaises(TypeCheckError):
            self.checked('let count: Number = 1\nset count = "many"')

    def test_typed_function_and_named_arguments(self):
        source='''function greet(name: Text, greeting: Text = "Hello") -> Text
    return "{greeting}, {name}!"
end
say greet(name = "World")
say greet(name = "LUMA", greeting = "Welcome")
'''
        output=[]
        program=self.checked(source)
        Interpreter(output.append,source=source,filename="advanced.luma").run(program)
        self.assertEqual(output,["Hello, World!","Welcome, LUMA!"])

    def test_rejects_bad_function_argument(self):
        source='''function double(value: Number) -> Number
    return value * 2
end
say double("two")
'''
        with self.assertRaises(TypeCheckError): self.checked(source)

    def test_rejects_wrong_function_return_type(self):
        source='''function count() -> Number
    return "not a number"
end
'''
        with self.assertRaises(TypeCheckError): self.checked(source)

    def test_named_arguments_validate_names_and_duplicates(self):
        source='''function greet(name: Text) -> Text
    return name
end
say greet(unknown = "x")
'''
        with self.assertRaises(TypeCheckError): self.checked(source)

    def test_duplicate_named_arguments_are_rejected(self):
        source='''function greet(name: Text) -> Text
    return name
end
say greet(name = "one", name = "two")
'''
        with self.assertRaises(TypeCheckError): self.checked(source)

    def test_generic_function_infers_type_parameter(self):
        source='''function first<T>(items: List<T>) -> T
    return items[0]
end
say first([10, 20, 30])
'''
        program=self.checked(source)
        output=[]
        Interpreter(output.append,source=source,filename="advanced.luma").run(program)
        self.assertEqual(output,["10"])

    def test_generic_identity_infers_multiple_types(self):
        source='''function identity<T>(value: T) -> T
    return value
end
say identity(42)
say identity("LUMA")
'''
        program=self.checked(source)
        output=[]
        Interpreter(output.append,source=source,filename="advanced.luma").run(program)
        self.assertEqual(output,["42","LUMA"])

    def test_native_compiler_erases_type_aliases(self):
        from luma.compiler import compile_file
        from pathlib import Path
        import subprocess
        import tempfile
        source='''type UserId = Number
let identifier: UserId = 42
say identifier
'''
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"alias.luma"
            path.write_text(source,encoding="utf-8")
            check_program(compile_source(source,str(path)),filename=str(path),source=source)
            executable=compile_file(path,Path(temp)/"alias")
            result=subprocess.run([str(executable)],capture_output=True,text=True,check=True)
            self.assertEqual(result.stdout.strip(),"42")

    def test_native_compiler_rejects_generic_functions_explicitly(self):
        from luma.compiler import compile_file, CompileError
        from pathlib import Path
        import tempfile
        source='''function identity<T>(value: T) -> T
    return value
end
say identity(42)
'''
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"generic.luma"
            path.write_text(source,encoding="utf-8")
            with self.assertRaisesRegex(CompileError,"generic functions are not yet supported"):
                compile_file(path)

    def test_generic_parameter_must_be_inferable(self):
        source='''function empty<T>() -> T
    return nil
end
say empty()
'''
        with self.assertRaisesRegex(TypeCheckError,"Cannot infer generic type"):
            self.checked(source)

    def test_type_alias_resolves_to_underlying_contract(self):
        source='''type UserId = Number
let identifier: UserId = 42
set identifier = "wrong"
'''
        with self.assertRaises(TypeCheckError):
            self.checked(source)

    def test_recursive_type_alias_is_rejected(self):
        source='''type Loop = List<Loop>
let value: Loop = []
'''
        with self.assertRaisesRegex(TypeCheckError,"Recursive type alias"):
            self.checked(source)

    def test_type_alias_accepts_underlying_type(self):
        source='''type UserId = Number
let identifier: UserId = 42
say identifier
'''
        program=self.checked(source)
        output=[]
        Interpreter(output.append,source=source,filename="advanced.luma").run(program)
        self.assertEqual(output,["42"])

    def test_legacy_unannotated_program_remains_valid(self):
        source='''let x = 4
function add(a, b = 2)
    return a + b
end
say add(x)
'''
        output=[]
        program=self.checked(source)
        Interpreter(output.append,source=source,filename="advanced.luma").run(program)
        self.assertEqual(output,["6"])


if __name__=="__main__": unittest.main()
