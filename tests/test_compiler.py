import shutil, subprocess, tempfile, unittest
from pathlib import Path
from luma.compiler import compile_file, CompileError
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
        self.assertIn("#line",debug_source.read_text(encoding="utf-8"))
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
        root=Path(tempfile.mkdtemp());source=root/"main.luma";source.write_text("let xs = [1, 2]\nsay xs\n")
        with self.assertRaises(CompileError):compile_file(source,root/"out")
    def test_ir_constant_folding(self):
        program=parse(lex("let answer = 2 + 3 * 4\nsay answer\n"))
        module=optimize(lower_program(program));expr=module.body[0].children[0]
        self.assertEqual(expr.op,"literal");self.assertEqual(expr.args[0],14)

if __name__=="__main__":unittest.main()
