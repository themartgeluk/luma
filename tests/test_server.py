from __future__ import annotations
import json, tempfile, unittest
from pathlib import Path
from luma.server import LumaServerApp, build_project, init_project

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "src").mkdir()
        (self.root / "public").mkdir()
    def tearDown(self): self.temp.cleanup()
    def write_app(self, source): (self.root / "src/main.luma").write_text(source, encoding="utf-8")
    def test_json_route_and_params(self):
        self.write_app('function user(request)\n return {id: request.params.id, search: request.query.q, method: request.method}\nend\nroute("GET", "/users/{id}", user)\n')
        result = LumaServerApp(self.root).dispatch("GET", "/users/42?q=hello")
        self.assertEqual(result.status, 200)
        self.assertEqual(json.loads(result.body), {"id":"42","search":"hello","method":"GET"})
    def test_post_json_and_status(self):
        self.write_app('function create(request)\n return respond({ok: true, received: request.json}, 201, {Location: "/items/1"})\nend\nroute("POST", "/items", create)\n')
        result = LumaServerApp(self.root).dispatch("POST", "/items", {"Content-Type":"application/json"}, b'{"name":"test"}')
        self.assertEqual(result.status, 201)
        self.assertEqual(result.headers["Location"], "/items/1")
        self.assertEqual(json.loads(result.body)["received"]["name"], "test")
    def test_malformed_and_oversized(self):
        self.write_app('function home(request)\n return {ok: true}\nend\nroute("/", home)\n')
        app = LumaServerApp(self.root, max_body=8)
        self.assertEqual(app.dispatch("POST", "/", {"Content-Type":"application/json"}, b"{bad").status, 400)
        self.assertEqual(app.dispatch("POST", "/", {}, b"0123456789").status, 413)
    def test_middleware_short_circuit(self):
        self.write_app('function guard(request)\n return respond({error: "blocked"}, 401)\nend\nfunction home(request)\n return {ok: true}\nend\nmiddleware(guard)\nroute("/", home)\n')
        result = LumaServerApp(self.root).dispatch("GET", "/")
        self.assertEqual(result.status, 401)
        self.assertEqual(json.loads(result.body), {"error":"blocked"})
    def test_static_path_confined(self):
        (self.root / "public/hello.txt").write_text("hello", encoding="utf-8")
        self.write_app('function home(request)\n return {ok: true}\nend\nroute("/", home)\n')
        app = LumaServerApp(self.root)
        self.assertEqual(app.dispatch("GET", "/hello.txt").body, b"hello")
        self.assertEqual(app.dispatch("GET", "/../../secret").status, 404)
    def test_health_head_and_options(self):
        self.write_app('function home(request)\n return {ok: true}\nend\nroute("GET", "/", home)\n')
        app = LumaServerApp(self.root)
        self.assertEqual(json.loads(app.dispatch("GET", "/health").body), {"status":"ok"})
        self.assertEqual(app.dispatch("HEAD", "/").status, 200)
        self.assertEqual(app.dispatch("OPTIONS", "/").status, 204)
    def test_init_build(self):
        parent = self.root / "projects"; parent.mkdir()
        project = init_project("api", parent)
        self.assertTrue((project / ".env.example").is_file())
        self.assertEqual(len(LumaServerApp(project).routes), 1)
        self.assertTrue((build_project(project) / ".luma-server-build.json").is_file())

if __name__ == "__main__": unittest.main()
