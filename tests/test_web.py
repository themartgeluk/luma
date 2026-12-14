from __future__ import annotations
import json, tempfile, threading, urllib.request, urllib.parse, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from luma.web import LumaWebApp, element, render, Database, build_project, init_project, validate_page_options
from luma.cli import compile_source
from luma.interpreter import Interpreter

class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
        (self.root/"src").mkdir(); (self.root/"public").mkdir()
    def tearDown(self): self.temp.cleanup()
    def write_app(self,source):
        (self.root/"luma.toml").write_text('[project]\nname="test"\nversion="1.0.0"\nentry-point="src/main.luma"\n')
        (self.root/"src/main.luma").write_text(source)
    def test_html_escapes_text_and_attributes(self):
        markup=render(element("p",{"title":'"<x>'},["<script>alert(1)</script>"]))
        self.assertIn("&lt;script&gt;",markup); self.assertIn("&quot;&lt;x&gt;",markup)
        with self.assertRaises(ValueError): element("img",{"onerror":"alert(1)"},[])
    def test_page_metadata_and_asset_injection(self):
        self.write_app('function home(request)\n return page("Mijn site", element("main", {}, ["Welkom"]), {lang: "nl-NL", description: "Een LUMA website", theme_color: "#123456", robots: "index,follow", og_title: "Mijn site", og_description: "Open Graph tekst", og_image: "/social.png", canonical: "https://example.com/", favicon: "/favicon.svg", stylesheets: ["/site.css"], scripts: ["/app.js"]})\nend\nroute("/", home)')
        response = LumaWebApp(self.root).dispatch("GET", "/", {}, b"")
        self.assertIn('<html lang="nl-NL">', response.body)
        self.assertIn('<meta name="description" content="Een LUMA website">', response.body)
        self.assertIn('<meta name="theme-color" content="#123456">', response.body)
        self.assertIn('<link rel="stylesheet" href="/site.css">', response.body)
        self.assertIn('<script src="/app.js" defer></script>', response.body)
        self.assertIn('<meta name="robots" content="index,follow">', response.body)
        self.assertIn('<meta property="og:title" content="Mijn site">', response.body)
        self.assertIn('<meta property="og:description" content="Open Graph tekst">', response.body)
        self.assertIn('<meta property="og:image" content="/social.png">', response.body)
        self.assertIn('<link rel="canonical" href="https://example.com/">', response.body)
        self.assertIn('<link rel="icon" href="/favicon.svg">', response.body)

    def test_page_rejects_unsafe_asset_urls(self):
        with self.assertRaises(ValueError):
            validate_page_options({"scripts": ["javascript:alert(1)"]})
        with self.assertRaises(ValueError):
            validate_page_options({"stylesheets": ["//attacker.example/site.css"]})

    def test_renderer_rejects_unsafe_navigation_urls(self):
        with self.assertRaises(ValueError):
            render(element("a", {"href": "javascript:alert(1)"}, ["click"]))
        with self.assertRaises(ValueError):
            render(element("img", {"src": "//attacker.example/image.png"}, []))
        with self.assertRaises(ValueError):
            element("iframe", {"srcdoc": "<script>alert(1)</script>"}, [])
        with self.assertRaises(ValueError):
            render(element("object", {"data": "data:text/html,hello"}, []))
        with self.assertRaises(ValueError):
            render(element("img", {"srcset": "https://safe.example/a.png 1x, javascript:alert(1) 2x"}, []))
        with self.assertRaises(ValueError):
            render(element("meta", {"http-equiv": "refresh", "content": "0;url=/other"}, []))

    def test_renderer_handles_boolean_and_aria_attributes(self):
        markup = render(element("button", {"disabled": True, "aria-expanded": True, "data-ready": True}, ["Open"]))
        self.assertIn(" disabled", markup)
        self.assertIn('aria-expanded="true"', markup)
        self.assertIn('data-ready="true"', markup)

    def test_route_params_query_and_page_rendering(self):
        self.write_app('function user(request)\n return page("User", element("h1", {}, ["User {request.params.id} / {request.query.q}"]))\nend\nroute("/users/{id}", user)')
        response=LumaWebApp(self.root).dispatch("GET","/users/42?q=hello",{},b"")
        self.assertEqual(response.status,200); self.assertIn("User 42 / hello",response.body)
    def test_api_json(self):
        self.write_app('function hello(request)\n return {message: "hello", method: request.method}\nend\napi("/api/hello", "GET", hello)')
        response=LumaWebApp(self.root).dispatch("GET","/api/hello",{},b"")
        self.assertEqual(json.loads(response.body),{"message":"hello","method":"GET"})
    def test_sqlite_parameterized_values_and_confined_path(self):
        db=Database("data/test.db",self.root); table=db.table("users"); table.create({"name":"TEXT"})
        value="Alex'); DROP TABLE users; --"; table.insert({"name":value})
        self.assertEqual(table.find("name",value)["name"],value); self.assertEqual(table.count(),1)
        with self.assertRaises(ValueError): Database("../outside.db",self.root)
    def test_database_native_bridge_inside_luma_handler(self):
        self.write_app('function home(request)\n let db = sqlite("data/test.db")\n let users = db.table("users")\n users.create({name: "TEXT"})\n users.insert({name: "Sam"})\n return page("User", element("p", {}, [users.find("name", "Sam").name]))\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertIn("Sam",response.body)
    def test_csrf_rejects_missing_token(self):
        self.write_app('function submit(request)\n return {ok: true}\nend\napi("/submit", "POST", submit)')
        self.assertEqual(LumaWebApp(self.root).dispatch("POST","/submit",{"Content-Type":"application/json"},b"{}").status,403)
    def test_static_assets_and_traversal(self):
        (self.root/"public/site.css").write_text("body{}")
        self.write_app('function home(request)\n return page("Home", element("h1", {}, ["ok"]))\nend\nroute("/", home)')
        app=LumaWebApp(self.root)
        self.assertEqual(app.dispatch("GET","/site.css",{},b"").body,"body{}")
        self.assertEqual(app.static("/../secret.txt").status,404)
    def test_live_reload(self):
        self.write_app('function home(request)\n return page("A", element("p", {}, ["A"]))\nend\nroute("/", home)')
        app=LumaWebApp(self.root,dev=True); self.assertIn("A",app.dispatch("GET","/",{},b"").body)
        self.write_app('function home(request)\n return page("B", element("p", {}, ["B"]))\nend\nroute("/", home)')
        app.stamp=0; self.assertIn("B",app.dispatch("GET","/",{},b"").body)
    def test_all_web_example_projects_build_and_render(self):
        import shutil
        source_root=Path(__file__).parent.parent/"examples"/"web"
        for name in ("portfolio","blog","interactive","sitebuilder"):
            project=self.root/name
            shutil.copytree(source_root/name,project)
            app=LumaWebApp(project, dev=True)
            page=app.dispatch("GET","/",{},b"")
            self.assertEqual(page.status,200,f"{name}: {page.body}")
            self.assertIn("<html",page.body,name)
            if name == "sitebuilder":
                self.assertIn('name="description"', page.body)
                self.assertIn('href="/site.css"', page.body)
                self.assertIn('src="/site.js"', page.body)
                self.assertIn("Build the web.", page.body)
            build_project(project)
        api=LumaWebApp(self.root/"interactive").dispatch("GET","/api/hello?from=test",{},b"")
        self.assertEqual(json.loads(api.body)["query"]["from"],"test")
    def test_build_copies_lockfile_and_installed_packages(self):
        self.write_app('function home(request)\n return page("Home", element("p", {}, ["ok"]))\nend\nroute("/", home)')
        (self.root/"luma.lock").write_text("lock-version = 1")
        package=self.root/".luma/packages/example/1.0.0"
        package.mkdir(parents=True); (package/"main.luma").write_text("say 1")
        dist=build_project(self.root)
        self.assertTrue((dist/"luma.lock").is_file())
        self.assertTrue((dist/".luma/packages/example/1.0.0/main.luma").is_file())
    def test_build_and_init(self):
        self.write_app('function home(request)\n return page("Home", element("h1", {}, ["ok"]))\nend\nroute("/", home)')
        dist=build_project(self.root); self.assertTrue((dist/".luma-build.json").is_file())
        other=Path(self.temp.name)/"generated"; other.mkdir(); project=init_project("sample",other)
        self.assertEqual(LumaWebApp(project).dispatch("GET","/",{},b"").status,200)
    def test_real_http_and_csrf_form(self):
        self.write_app('function home(request)\n return page("Form", element("form", {method: "post", action: "/submit"}, [csrf(), element("input", {name: "name"}), element("button", {type: "submit"}, ["Send"])]))\nend\nfunction submit(request)\n return page("Thanks", element("p", {}, ["Hello {request.form.name}"]))\nend\nroute("/", home)\napi("/submit", "POST", submit)')
        app=LumaWebApp(self.root)
        class Handler(BaseHTTPRequestHandler):
            def run_app(self):
                size=int(self.headers.get("Content-Length","0") or 0); body=self.rfile.read(size) if size else b""
                result=app.dispatch(self.command,self.path,dict(self.headers.items()),body)
                payload=result.body if isinstance(result.body,bytes) else str(result.body).encode()
                self.send_response(result.status); self.send_header("Content-Type",result.content_type)
                for k,v in result.headers.items(): self.send_header(k,v)
                self.send_header("Content-Length",str(len(payload))); self.end_headers(); self.wfile.write(payload)
            do_GET=run_app; do_POST=run_app
            def log_message(self,*args): pass
        server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            url=f"http://127.0.0.1:{server.server_address[1]}/"; response=urllib.request.urlopen(url)
            html_doc=response.read().decode(); cookie=response.headers.get("Set-Cookie").split(";",1)[0]
            self.assertIn("Form",html_doc); token=cookie.split("=",1)[1]
            data=urllib.parse.urlencode({"csrf_token":token,"name":"Jamie"}).encode()
            request=urllib.request.Request(url+"submit",data=data,headers={"Cookie":cookie,"Content-Type":"application/x-www-form-urlencoded"})
            self.assertIn("Hello Jamie",urllib.request.urlopen(request).read().decode())
        finally:
            server.shutdown(); server.server_close(); thread.join(timeout=2)

if __name__=="__main__": unittest.main()
