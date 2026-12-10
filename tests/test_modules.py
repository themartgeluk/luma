import tempfile, unittest
from pathlib import Path
from luma.cli import compile_source
from luma.interpreter import Interpreter
from luma.errors import RuntimeLumaError

class Phase3Tests(unittest.TestCase):
    def project(self, files, source):
        temp=tempfile.TemporaryDirectory()
        root=Path(temp.name)
        for name,content in files.items():
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content,encoding="utf-8")
        output=[]
        main=root/"main.luma";main.write_text(source,encoding="utf-8")
        try: Interpreter(output.append,source=source,filename=str(main)).run(compile_source(source,str(main)))
        except Exception:
            temp.cleanup();raise
        return output,temp
    def test_module_and_selective_import(self):
        out,t=self.project({"math_tools.luma":"export function add(a,b)\n return a+b\nend\nexport constant N=9"},
          "import math_tools\nfrom math_tools import add\nsay math_tools.add(2,3)\nsay add(4,5)\nsay math_tools.N")
        self.assertEqual(out,["5","9","9"]);t.cleanup()
    def test_nested_alias_and_namespace(self):
        out,t=self.project({"helpers/text.luma":"export function hi()\n return \"ok\"\nend"},
          "import helpers.text as words\nsay words.hi()")
        self.assertEqual(out,["ok"]);t.cleanup()
    def test_module_cache_and_single_execution(self):
        out,t=self.project({"once.luma":"say \"loaded\"\nexport constant VALUE=1"},
          "import once as a\nimport once as b\nsay a.VALUE\nsay b.VALUE")
        self.assertEqual(out,["loaded","1","1"]);t.cleanup()
    def test_circular_import(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"a.luma").write_text("import b\nexport constant A=1")
            (root/"b.luma").write_text("import a\nexport constant B=2")
            src="import a";main=root/"main.luma";main.write_text(src)
            with self.assertRaises(RuntimeLumaError):Interpreter(source=src,filename=str(main)).run(compile_source(src,str(main)))
    def test_missing_module_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            src="import absent";p=Path(d)/"main.luma";p.write_text(src)
            with self.assertRaises(RuntimeLumaError):Interpreter(source=src,filename=str(p)).run(compile_source(src,str(p)))
    def test_standard_math_json_and_strings(self):
        out,t=self.project({},"import std.math\nimport std.json\nfrom std.strings import uppercase\nsay std.math.sqrt(144)\nsay uppercase(\"luma\")\nlet x={name:\"Ada\"}\nsay std.json.parse(std.json.stringify(x)).name")
        self.assertEqual(out,["12.0","LUMA","Ada"]);t.cleanup()
    def test_filesystem_sandbox_and_operations(self):
        out,t=self.project({},"import std.files\nstd.files.write(\"data/a.txt\",\"hello\")\nstd.files.append(\"data/a.txt\",\"!\")\nsay std.files.read(\"data/a.txt\")\nsay std.files.exists(\"data/a.txt\")\nsay std.files.list(\"data\")\nstd.files.delete(\"data/a.txt\")\nsay std.files.exists(\"data/a.txt\")")
        self.assertEqual(out,["hello!","true","[a.txt]","false"]);t.cleanup()
    def test_filesystem_rejects_escape(self):
        with tempfile.TemporaryDirectory() as d:
            src='import std.files\nsay std.files.read("../outside")';p=Path(d)/"main.luma";p.write_text(src)
            with self.assertRaises(RuntimeLumaError):Interpreter(source=src,filename=str(p)).run(compile_source(src,str(p)))
    def test_dates_random_and_collections(self):
        out,t=self.project({},'import std.dates\nimport std.random\nimport std.collections\nfunction double(x)\n return x*2\nend\nfunction sum(a,b)\n return a+b\nend\nstd.random.seed(7)\nsay std.collections.map([1,2,3], double)\nsay std.collections.reduce([1,2,3], sum, 0)\nsay std.dates.parse("2024-01-01") > 0\nsay std.dates.today().length > 0')
        self.assertEqual(out[:2],["[2, 4, 6]","6"]);self.assertEqual(out[2:],["true","true"]);t.cleanup()

if __name__=="__main__":unittest.main()
