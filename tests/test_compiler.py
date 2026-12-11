import shutil, subprocess, tempfile, unittest
from pathlib import Path
from luma.compiler import compile_file, CompileError, find_c_compiler
from luma.lexer import lex
from luma.parser import parse
from luma.ir import lower_program, optimize
from luma.interpreter import Interpreter

class CompilerTests(unittest.TestCase):
    def compile_text(self,text,mode="debug"):
        root=Path(tempfile.mkdtemp());source=root/"main.luma";source.write_text(text,encoding="utf-8")
        output=root/("program.exe" if __import__("os").name=="nt" else "program")
        return compile_file(source,output,mode)
    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_output_matches_interpreter(self):
        source='let x = 2 + 3 * 4\nsay x\nif x > 10\n    say "ok"\nend\nrepeat 2 times\n    say true\nend\n'
        interpreted=[];program=parse(lex(source),source);Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source);(exe.parent/"main.luma").unlink();result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0);self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        debug_source=exe.parent/".luma"/(exe.name+".c")
        self.assertTrue(debug_source.exists())
        self.assertIn("LumaInstruction",debug_source.read_text(encoding="utf-8"))
    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_release_build(self):
        exe=self.compile_text("say 6 * 7\n","release")
        self.assertEqual(subprocess.check_output([str(exe)],text=True),"42\n")
    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_runtime_division_error(self):
        exe=self.compile_text("say 1 / 0\n")
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,70);self.assertIn("division by zero",result.stderr)
    def test_unsupported_features_fail_closed(self):
        root=Path(tempfile.mkdtemp());source=root/"main.luma";source.write_text("import std.math\n")
        with self.assertRaises(CompileError):compile_file(source,root/"out")
    def test_ir_constant_folding(self):
        program=parse(lex("let answer = 2 + 3 * 4\nsay answer\n"))
        module=optimize(lower_program(program));expr=module.body[0].children[0]
        self.assertEqual(expr.op,"literal");self.assertEqual(expr.args[0],14)


    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_plugin_call_through_vm(self):
        source='function calculate(value)\n    return plugins.math_tools.add(value, 23)\nend\nsay calculate(19)\n'
        exe=self.compile_text(source)
        generated=exe.parent/".luma"/(exe.name+".c")
        runtime=Path(__file__).resolve().parents[1]/"native"/"runtime"
        harness=exe.parent/"host.c"
        harness.write_text("""
#include "luma_vm.h"
#include <stdio.h>
int luma_program_run(LumaRuntime *);
static LumaValue add(LumaRuntime *rt,const LumaValue *args,size_t count) {
    (void)rt;
    if (count != 2 || args[0].type != LUMA_NUMBER || args[1].type != LUMA_NUMBER) return luma_nil();
    return luma_number(args[0].as.number + args[1].as.number);
}
int main(void) {
    LumaRuntime *rt=luma_runtime_new();
    if (!rt) return 70;
    if (!luma_runtime_grant_capability(rt,"math.add") ||
        !luma_plugin_register_function(rt,"math_tools","add",add,2,2,"math.add") ||
        !luma_runtime_seal_plugins(rt)) return 71;
    int status=luma_program_run(rt);
    const char *error=luma_runtime_error(rt);
    if (error) fprintf(stderr,"%s\\n",error);
    luma_runtime_free(rt);
    return status;
}
""",encoding="utf-8")
        output=exe.parent/("host.exe" if __import__("os").name=="nt" else "host")
        command=[find_c_compiler(),"-std=c11","-DLUMA_NO_MAIN","-I",str(runtime),
                 str(generated),str(harness),str(runtime/"luma_vm.c"),
                 str(runtime/"luma_runtime.c"),str(runtime/"luma_stdlib.c"),"-lm","-o",str(output)]
        built=subprocess.run(command,capture_output=True,text=True)
        self.assertEqual(built.returncode,0,built.stderr)
        result=subprocess.run([str(output)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"42\n")


    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_input_builtin_matches_interpreter(self):
        source = 'let answer = input("Name? ")\nsay answer\n'
        interpreted=[]
        program=parse(lex(source),source)
        Interpreter(source=source,output=interpreted.append,input_fn=lambda prompt: "LUMA").run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],input="LUMA\n",capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"Name? LUMA\n")
        self.assertEqual(result.stdout,"Name? "+"".join(str(value)+"\n" for value in interpreted))

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_user_functions_and_local_scope(self):
        source = """let base = 10
function calculate(value)
    let result = value + base
    set result += 1
    return result
end
say calculate(2)
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"13\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_recursive_and_mutually_recursive_functions(self):
        source = """function factorial(n)
    if n <= 1
        return 1
    end
    return n * factorial(n - 1)
end
function is_even(n)
    if n == 0
        return true
    end
    return is_odd(n - 1)
end
function is_odd(n)
    if n == 0
        return false
    end
    return is_even(n - 1)
end
say factorial(6)
say is_even(12)
say is_odd(9)
"""
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"720\ntrue\ntrue\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_function_loops_have_per_call_state(self):
        source = """function sum_to(n)
    let total = 0
    repeat n times
        set total += n
        set n -= 1
    end
    return total
end
say sum_to(4)
say sum_to(3)
"""
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"10\n6\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_function_call_depth_is_bounded(self):
        source = """function descend(n)
    if n == 0
        return 0
    end
    return descend(n - 1)
end
say descend(300)
"""
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,70)
        self.assertIn("maximum native function call depth exceeded",result.stderr)

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_list_literals_indexing_and_mutation(self):
        source = """let values = [4, 8, 15]
say values[0]
say values[-1]
set values[1] = 16
say values[1]
say values.length
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"4\n15\n16\n3\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_object_literals_property_and_key_mutation(self):
        source = """let profile = {name: "LUMA", version: 1}
say profile.name
say profile["name"]
set profile.version = 2
set profile["active"] = true
say profile.version
say profile.active
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"LUMA\nLUMA\n2\ntrue\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_collection_values_are_isolated_per_function_call(self):
        source = """function make_value()
    let values = [1]
    set values[0] = 9
    return values[0]
end
say make_value()
say make_value()
"""
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"9\n9\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_nested_collections_and_object_indexing(self):
        source = """let data = {items: [3, 5], meta: {ok: true}}
say data.items[1]
say data["meta"].ok
set data.items[-1] = 8
say data.items[1]
"""
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"5\ntrue\n8\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_list_index_errors_are_reported(self):
        source = "let values = [1]\nsay values[2]\n"
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,70)
        self.assertIn("list index out of bounds",result.stderr)

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_object_index_requires_string_key(self):
        source = 'let data = {name: "LUMA"}\nsay data[0]\n'
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,70)
        self.assertIn("native indexing requires",result.stderr)

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_string_and_list_concatenation_match_interpreter(self):
        source = """let greeting = "héllo" + " world"
let combined = [1, 2] + [3, 4]
say greeting
say greeting[1]
say greeting[-1]
say greeting.length
say combined[2]
say combined.length
"""
        tokens=lex(source)
        string_tokens=[token.value for token in tokens if token.kind=="STRING"]
        self.assertEqual(string_tokens[:2],["héllo"," world"])
        program=parse(tokens,source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        self.assertEqual(interpreted,["héllo world","é","d","11","3","4"])
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"héllo world\né\nd\n11\n3\n4\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_string_index_keeps_source_alive_during_gc(self):
        source = 'let huge = "' + ("x" * 70000) + '"\nsay huge[0]\nsay huge[-1]\nsay huge.length\n'
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"x\nx\n70000\n")

    def test_native_function_unsupported_defaults_fail_closed(self):
        source=Path(tempfile.mkdtemp())/"main.luma"
        source.write_text('function greet(name = "world")\n    return name\nend\n',encoding="utf-8")
        with self.assertRaisesRegex(CompileError,"default parameters"):
            compile_file(source,source.parent/"out")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_function_arity_is_checked_at_runtime(self):
        source=Path(tempfile.mkdtemp())/"main.luma"
        source.write_text("function add(a, b)\n    return a + b\nend\nsay add(1)\n",encoding="utf-8")
        exe=compile_file(source,source.parent/"out")
        result=subprocess.run([str(exe)],capture_output=True,text=True)
        self.assertEqual(result.returncode,70)
        self.assertIn("argument count",result.stderr)

    def test_native_return_outside_function_fails_closed(self):
        source=Path(tempfile.mkdtemp())/"main.luma"
        source.write_text("return 42\n",encoding="utf-8")
        with self.assertRaisesRegex(CompileError,"return can only"):
            compile_file(source,source.parent/"out")


    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_function_values_can_be_assigned_passed_and_returned(self):
        source = """function triple(value)
    return value * 3
end
function apply(operation, value)
    return operation(value)
end
function get_transform()
    return triple
end
let transform = get_transform()
say apply(transform, 14)
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"42\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_function_values_work_inside_collections(self):
        source = """function triple(value)
    return value * 3
end
let callbacks = [triple]
let operations = {transform: triple}
say callbacks[0](7)
say operations.transform(14)
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"21\n42\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_non_callable_function_value_fails_at_runtime(self):
        exe=self.compile_text("let value = 42\nsay value()\n")
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,70)
        self.assertTrue(result.stderr.strip())

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_nested_closures_capture_and_mutate_outer_locals(self):
        source = """function make_counter(start)
    let value = start
    function next()
        set value += 1
        return value
    end
    return next
end
let first = make_counter(40)
let second = make_counter(8)
say first()
say first()
say second()
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"41\n42\n9\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_nested_closures_share_environment_and_support_mutual_recursion(self):
        source = """function make_pair(start)
    let value = start
    function increment()
        set value += 1
        return value
    end
    function current()
        return value
    end
    return {increment: increment, current: current}
end
function make_even()
    function even(n)
        if n == 0
            return true
        end
        return odd(n - 1)
    end
    function odd(n)
        if n == 0
            return false
        end
        return even(n - 1)
    end
    return even
end
let pair = make_pair(5)
say pair.increment()
say pair.current()
let is_even = make_even()
say is_even(12)
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"6\n6\ntrue\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_nested_closure_assignment_respects_lexical_shadowing(self):
        source = """function make_state()
    let value = 10
    function make_inner()
        let value = 20
        function update()
            set value += 1
            return value
        end
        return update
    end
    let inner = make_inner()
    set value += 1
    return {inner: inner, outer: value}
end
let state = make_state()
say state.inner()
say state.outer
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(x)+"\n" for x in interpreted))
        self.assertEqual(result.stdout,"21\n11\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_core_builtins_match_interpreter(self):
        source = """let values = range(1, 7, 2)
say type(values)
say length(values)
say values[1]
say number("42")
say length("héllo")
"""
        program=parse(lex(source),source)
        interpreted=[]
        Interpreter(source=source,output=interpreted.append).run(program)
        exe=self.compile_text(source)
        result=subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"".join(str(value)+"\n" for value in interpreted))
        self.assertEqual(result.stdout,"list\n3\n3\n42\n5\n")

    @unittest.skipUnless(shutil.which("cc") or shutil.which("clang") or shutil.which("gcc"),"C compiler unavailable")
    def test_native_builtin_example_builds_and_runs(self):
        example = Path(__file__).resolve().parents[1] / "examples" / "native-builtins.luma"
        source = example.read_text(encoding="utf-8")
        exe = self.compile_text(source)
        result = subprocess.run([str(exe)],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,"list\\n3\\n3\\n42\\n5\\n")

if __name__=="__main__":unittest.main()
