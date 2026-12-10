import json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from luma.cli import compile_source
from luma.interpreter import Interpreter
from luma.ai import Assistant, AIError
from luma.ml import build_ml
from luma.vectors import build_vectors
from luma.ai_cli import init_project
class FakeStreamResponse:
    def __init__(self,lines):self.lines=lines
    def __iter__(self):return iter(self.lines)
    def __enter__(self):return self
    def __exit__(self,*args):return False
class FakeResponse:
    def __init__(self,payload):self.payload=payload
    def read(self,n=-1):return self.payload
    def __enter__(self):return self
    def __exit__(self,*args):return False
class AITests(unittest.TestCase):
    def test_openai_compatible_chat_and_history(self):
        payload=json.dumps({"choices":[{"message":{"content":"Hello from mocked provider"}}],"usage":{"total_tokens":8}}).encode()
        with patch("urllib.request.urlopen",return_value=FakeResponse(payload)) as call:
            assistant=Assistant({"model":"mock-model","retries":0},Interpreter(),Path.cwd())
            self.assertEqual(assistant.ask("Hi"),"Hello from mocked provider");self.assertEqual(len(assistant.history),2)
            self.assertEqual(assistant.last_usage["total_tokens"],8);self.assertEqual(call.call_args.kwargs["timeout"],30.0)
    def test_streaming_calls_luma_callback(self):
        interpreter=Interpreter(output=lambda x:None,source='function on_chunk(chunk)\n say chunk\nend')
        interpreter.run(compile_source('function on_chunk(chunk)\n say chunk\nend'))
        callback=interpreter.globals.get("on_chunk");output=[];interpreter.output=output.append
        lines=[b'data: {"choices":[{"delta":{"content":"Hello "}}]}\n',b'data: {"choices":[{"delta":{"content":"world"}}]}\n',b'data: [DONE]\n']
        with patch("urllib.request.urlopen",return_value=FakeStreamResponse(lines)):
            assistant=Assistant({"model":"mock","retries":0},interpreter,Path.cwd())
            self.assertEqual(assistant.stream("hi",callback),"Hello world")
        self.assertEqual(output,["Hello ","world"])
    def test_bad_provider_payload(self):
        with patch("urllib.request.urlopen",return_value=FakeResponse(b"not-json")):
            assistant=Assistant({"model":"mock","retries":0},Interpreter(),Path.cwd())
            with self.assertRaises(AIError):assistant.ask("hello")
    def test_language_import_and_table_filter(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"sales.csv").write_text("name,sales\nA,50\nB,150\nC,200\n",encoding="utf-8")
            source='import std.data\nlet sales = std.data.read_csv("sales.csv")\nfunction high(row)\n return number(row.sales) > 100\nend\nlet selected = sales.where(high)\nsay selected.count()\nsay selected.average("sales")'
            out=[];Interpreter(out.append,source=source,filename=str(root/"main.luma")).run(compile_source(source))
            self.assertEqual(out,["2","175.0"])
    def test_linear_regression_and_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            ml=build_ml(Interpreter(),d);model=ml["linear_regression"].call([{"features":["size"],"target":"price"}])
            rows=[{"size":1,"price":3},{"size":2,"price":5},{"size":3,"price":7}]
            model.train(rows);self.assertAlmostEqual(model.predict({"size":4}),9,places=5)
            model.save("model.json");loaded=ml["load"].call(["model.json"]);self.assertAlmostEqual(loaded.predict({"size":5}),11,places=5)
    def test_neural_network_learns_simple_relation(self):
        with tempfile.TemporaryDirectory() as d:
            model=build_ml(Interpreter(),Path(d))["neural_network"].call([{"features":["x"],"target":"y","epochs":1200,"learning_rate":0.03,"hidden":5}])
            model.train([{"x":0,"y":1},{"x":1,"y":3},{"x":2,"y":5},{"x":3,"y":7}])
            self.assertLess(abs(model.predict({"x":2})-5),0.8)
    def test_vector_store_persistence_and_similarity(self):
        with tempfile.TemporaryDirectory() as d:
            store=build_vectors(d)["open"].call(["vectors.sqlite"]);ident=store.add("first",[1,0],{"topic":"test"});store.add("second",[0,1],{})
            results=store.search([0.9,0.1],2);self.assertEqual(results[0]["id"],ident)
            self.assertEqual(results[0]["metadata"]["topic"],"test");store.close()
    def test_luma_ai_api_configuration_does_not_require_key_at_import(self):
        source='import std.ai\nsay std.ai.similarity([1,0],[1,0])'
        out=[];Interpreter(out.append,source=source).run(compile_source(source));self.assertEqual(out,["1.0"])
    def test_model_algorithms(self):
        with tempfile.TemporaryDirectory() as d:
            ml=build_ml(Interpreter(),d);rows=[{"x":0,"label":"low"},{"x":1,"label":"low"},{"x":9,"label":"high"},{"x":10,"label":"high"}]
            tree=ml["decision_tree"].call([{"features":["x"],"target":"label"}]);tree.train(rows);self.assertEqual(tree.predict({"x":9.5}),"high")
            knn=ml["knn"].call([{"features":["x"],"target":"label","k":1}]);knn.train(rows);self.assertEqual(knn.predict({"x":0.1}),"low")
            clusters=ml["kmeans"].call([{"features":["x"],"clusters":2,"epochs":10}]);clusters.train([{"x":0},{"x":1},{"x":9},{"x":10}])
            self.assertIn(clusters.predict({"x":9.5}),(0,1))
    def test_ai_examples_parse(self):
        root=Path(__file__).resolve().parents[1]/"examples"/"ai"
        for path in root.glob("*/src/main.luma"):
            with self.subTest(example=path.parent.parent.name):
                compile_source(path.read_text(encoding="utf-8"),str(path))
    def test_ml_predictor_example_runs_without_provider(self):
        import shutil
        source_root=Path(__file__).resolve().parents[1]/"examples"/"ai"/"ml-predictor"
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);shutil.copytree(source_root/"data",root/"data")
            shutil.copy(source_root/"luma.toml",root/"luma.toml")
            (root/"src").mkdir();shutil.copy(source_root/"src/main.luma",root/"src/main.luma")
            path=root/"src/main.luma";source=path.read_text(encoding="utf-8");out=[]
            Interpreter(out.append,source=source,filename=str(path)).run(compile_source(source,str(path)))
            self.assertTrue((root/"models/house-price.json").is_file())
            self.assertIn("Prediction for 120 square metres:",out)
    def test_ai_project_init_and_name_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root=init_project("sample-ai",Path(d))
            self.assertTrue((root/"src/main.luma").is_file())
            self.assertTrue((root/".env.example").is_file())
            with self.assertRaises(ValueError):init_project("../outside",Path(d))
    def test_project_path_sandbox(self):
        with tempfile.TemporaryDirectory() as d:
            model=build_ml(Interpreter(),d)["linear_regression"].call([{"features":["x"],"target":"y"}])
            with self.assertRaises(PermissionError):model.save("../escape.json")
            with self.assertRaises(PermissionError):build_vectors(d)["open"].call(["../escape.sqlite"])
if __name__=="__main__":unittest.main()
