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
