import unittest
from luma.cli import compile_source
from luma.interpreter import Interpreter
from luma.errors import RuntimeLumaError, ParseError, LexError

class LanguageTests(unittest.TestCase):
    def run_luma(self, source, input_fn=lambda prompt: "answer"):
        output=[]
        Interpreter(output.append,input_fn,source=source,filename="test.luma").run(compile_source(source,"test.luma"))
        return output

    def test_phase1_compatibility(self):
        self.assertEqual(self.run_luma('let name = "LUMA"\nsay "Hi, {name}"\nrepeat 2 times\n say name\nend'),["Hi, LUMA","LUMA","LUMA"])
    def test_variables_types_and_constants(self):
        self.assertEqual(self.run_luma('let a=2\nlet b=2.5\nlet s="x"\nlet yes=true\nlet nothing=nil\nsay type(a)\nsay type(b)\nsay type(s)\nsay type(yes)\nsay type(nothing)'),["number","number","string","boolean","null"])
    def test_set_and_compound_assignment(self):
        self.assertEqual(self.run_luma('let x=10\nset x=4\nset x += 3\nset x *= 2\nsay x\nset x -= 4\nset x /= 2\nset x **= 2\nsay x'),["14","25.0"])
    def test_constant_reassignment_fails(self):
        with self.assertRaises(RuntimeLumaError):self.run_luma('constant PI=3.14\nset PI=4')
    def test_arithmetic_precedence_and_power(self):
        self.assertEqual(self.run_luma('say 2 + 3 * 4\nsay 2 ** 3 ** 2\nsay (2+3)*4'),["14","512","20"])
    def test_short_circuit_and_not_precedence(self):
        self.assertEqual(self.run_luma('say false and missing\nsay true or missing\nsay not 1 == 2'),["false","true","true"])
    def test_string_ops_and_multiline(self):
        self.assertEqual(self.run_luma('let s=" hello "\nsay s.trim().upper()\nsay s.lower().contains("ell")\nsay s.replace("hello", "LUMA")\nsay s.length\nsay "a" + "b"\nsay """first\nsecond"""'),["HELLO","true"," LUMA ","7","ab","first\nsecond"])
    def test_elif(self):
        self.assertEqual(self.run_luma('let n=75\nif n>=90\n say "A"\notherwise if n>=70\n say "B"\notherwise\n say "C"\nend'),["B"])
    def test_while_break_continue(self):
        src='let n=0\nlet total=0\nwhile n<10\n set n += 1\n if n==3\n  continue\n end\n if n==6\n  break\n end\n set total += n\nend\nsay total'
        self.assertEqual(self.run_luma(src),["12"])
    def test_function_optional_recursion(self):
        src='function fact(n, acc=1)\n if n<=1\n  return acc\n end\n return fact(n-1,acc*n)\nend\nsay fact(5)'
        self.assertEqual(self.run_luma(src),["120"])
    def test_local_scope(self):
        self.assertEqual(self.run_luma('let x=1\nfunction f()\n let x=9\n return x\nend\nsay f()\nsay x'),["9","1"])
    def test_lists_objects_and_mutation(self):
        src='let fruits=["apple","banana"]\nfruits.add("orange")\nsay fruits[0]\nsay fruits.length\nlet user={name:"Alex",age:20}\nsay user.name\nset user.age=21\nsay user.age'
        self.assertEqual(self.run_luma(src),["apple","3","Alex","21"])
    def test_collection_methods_and_index_assignment(self):
        self.assertEqual(self.run_luma('let a=[1,2]\nset a[0]=7\nsay a.contains(2)\nsay a.pop()\nsay a[0]\na.remove(7)\na.clear()\nsay a.length'),["true","2","7","0"])
    def test_builtins(self):
        output=self.run_luma('say length("abc")\nsay number("12")\nsay text(true)\nsay range(3)\nsay length({a:1,b:2})\nsay type(range)\nsay clock()')
        self.assertEqual(output[:6],["3","12","true","[0, 1, 2]","2","function"])
        self.assertGreater(float(output[6]),0)
    def test_random_builtin_ranges(self):
        output=self.run_luma('say random()\nsay random(5)\nsay random(1, 2)')
        self.assertTrue(0 <= float(output[0]) <= 1)
        self.assertTrue(0 <= int(output[1]) <= 5)
        self.assertTrue(1 <= float(output[2]) <= 2)
    def test_input(self):
        self.assertEqual(self.run_luma('say input("Name? ")'),["answer"])
    def test_errors_have_source_context(self):
        with self.assertRaises(RuntimeLumaError) as ctx:self.run_luma('let x=1\nsay missing')
        self.assertEqual(ctx.exception.filename,"test.luma")
        self.assertEqual(ctx.exception.line,2)
        self.assertIn("say missing",str(ctx.exception))
    def test_diagnostics_expose_stable_codes_and_suggestions(self):
        from luma.errors import LumaError
        with self.assertRaises(LexError):
            compile_source("say @", "bad.luma")
        with self.assertRaises(ParseError):
            compile_source("let = 3", "bad.luma")
        runtime = RuntimeLumaError("example", filename="sample.luma", line=2, column=3,
                                   source="one\\ntwo", suggestion="check the value")
        self.assertEqual(runtime.code, "LUMA3001")
        self.assertIn("suggestion: check the value", str(runtime))
        self.assertIsInstance(runtime, LumaError)
    def test_invalid_syntax_and_lexing(self):
        with self.assertRaises(ParseError):compile_source('let = 3','bad.luma')
        with self.assertRaises(LexError):compile_source('say @','bad.luma')
    def test_invalid_operations(self):
        with self.assertRaises(RuntimeLumaError):self.run_luma('say 2 + "x"')
        with self.assertRaises(RuntimeLumaError):self.run_luma('say 1/0')
    def test_loop_guard_and_invalid_break(self):
        with self.assertRaises(RuntimeLumaError):self.run_luma('while true\\n say "x"\\nend')
        with self.assertRaises(RuntimeLumaError):self.run_luma('break')
        with self.assertRaises(RuntimeLumaError):self.run_luma('function f()\\n break\\nend\\nrepeat 1 times\\n f()\\nend')
    def test_nested_function_and_function_call_errors(self):
        self.assertEqual(self.run_luma('function outer(x)\\n function inner(y)\\n  return x+y\\n end\\n return inner(4)\\nend\\nsay outer(3)'),["7"])
        with self.assertRaises(RuntimeLumaError):self.run_luma('let x=2\\nsay x()')
        with self.assertRaises(RuntimeLumaError):self.run_luma('function f(a)\\n return a\\nend\\nsay f()')

    def test_function_values_can_be_assigned_passed_and_returned(self):
        source = """function triple(value)
    return value * 3
end
function apply(operation, value)
    return operation(value)
end
let transform = triple
say apply(transform, 14)
"""
        self.assertEqual(self.run_luma(source), ["42"])

    def test_returned_closure_keeps_its_lexical_environment(self):
        source = """function make_adder(amount)
    function add(value)
        return value + amount
    end
    return add
end
let add_ten = make_adder(10)
say add_ten(32)
"""
        self.assertEqual(self.run_luma(source), ["42"])

    def test_closure_mutations_are_shared_and_persist_after_return(self):
        source = """function make_counter(start)
    let value = start
    function next()
        set value += 1
        return value
    end
    return next
end
let first = make_counter(40)
let second = make_counter(5)
say first()
say first()
say second()
say first()
"""
        self.assertEqual(self.run_luma(source), ["41", "42", "6", "43"])

    def test_two_closures_share_the_same_captured_binding(self):
        source = """function make_pair()
    let value = 0
    function increment()
        set value += 1
        return value
    end
    function read()
        return value
    end
    return {increment: increment, read: read}
end
let pair = make_pair()
say pair.increment()
say pair.read()
"""
        self.assertEqual(self.run_luma(source), ["1", "1"])

    def test_closure_values_can_live_in_collections(self):
        source = """function make_value()
    let captured = 42
    function read()
        return captured
    end
    return read
end
let callbacks = [make_value()]
say callbacks[0]()
"""
        self.assertEqual(self.run_luma(source), ["42"])

if __name__=="__main__":unittest.main()
