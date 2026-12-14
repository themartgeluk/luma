from __future__ import annotations
import io, json, tempfile, threading, urllib.request, urllib.parse, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from luma.web import LumaWebApp, element, render, Database, build_project, init_project, _page_options, _inline_style, _theme_css, CLIENT_JS, Response, _send_http_response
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
    def test_all_three_example_projects_build_and_render(self):
        import shutil
        source_root=Path(__file__).parent.parent/"examples"/"web"
        for name in ("portfolio","blog","interactive"):
            project=self.root/name
            shutil.copytree(source_root/name,project)
            app=LumaWebApp(project)
            page=app.dispatch("GET","/",{},b"")
            self.assertEqual(page.status,200,name)
            self.assertIn("<html",page.body,name)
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







    def test_browser_runtime_exposes_reactive_render_api(self):
        for api in ("render:", "refresh:", "get targetCount()"):
            self.assertIn(api, CLIENT_JS)
        self.assertIn("replaceChildren", CLIENT_JS)
        self.assertIn("createTextNode", CLIENT_JS)
        self.assertIn("LUMA reactive render failed", CLIENT_JS)

    def test_browser_runtime_exposes_reactive_and_dom_helpers(self):
        for api in ("json:", "on:", "state:", "bindText:", "bindValue:", "ready:"):
            self.assertIn(api, CLIENT_JS)
        self.assertIn("textContent", CLIENT_JS)
        self.assertIn('credentials: "same-origin"', CLIENT_JS)
        self.assertIn("removeEventListener", CLIENT_JS)

    def test_browser_runtime_javascript_syntax(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        result=subprocess.run([node,"--check",str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_browser_state_api_behaves_in_node(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-client.cjs"
        harness.write_text("""
const fs = require("fs");
const vm = require("vm");
const source = fs.readFileSync(process.argv[2], "utf8");
const context = {window: {}, document: {currentScript: null, readyState: "complete"}, fetch: async () => ({ok:true,status:200,text:async()=>"{}"}), Headers, Element: class Element {}};
vm.runInNewContext(source, context);
const state = context.window.luma.state(2);
let seen = [];
const off = state.subscribe(value => seen.push(value), {immediate:true});
state.set(value => value + 3);
state.update(value => value * 2);
if (state.get() !== 10 || seen.join(",") !== "2,5,10") throw new Error("state notifications or update failed");
off();
state.set(11);
if (seen.join(",") !== "2,5,10") throw new Error("unsubscribe failed");
state.destroy();
state.set(12);
if (state.get() !== 11) throw new Error("destroy should freeze state");
if (typeof context.window.luma.bindText !== "function" || typeof context.window.luma.json !== "function") throw new Error("missing browser helper");
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_browser_component_lifecycle_mounts_dynamic_nodes_and_cleans_up(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-lifecycle.cjs"
        harness.write_text(r"""
const fs = require("fs");
const vm = require("vm");
class FakeElement {
  constructor(name, classes = []) { this.nodeType = 1; this.name = name; this.classes = new Set(classes); this.children = []; this.parent = null; }
  matches(selector) { return selector === ".widget" && this.classes.has("widget"); }
  querySelectorAll(selector) { const found = []; const visit = node => { for (const child of node.children) { if (child.matches(selector)) found.push(child); visit(child); } }; visit(this); return found; }
  contains(node) { if (node === this) return true; return this.children.some(child => child.contains(node)); }
  append(node) { if (node.parent) node.parent.remove(node); this.children.push(node); node.parent = this; }
  remove(node) { this.children = this.children.filter(child => child !== node); node.parent = null; }
}
class FakeObserver {
  constructor(callback) { this.callback = callback; this.disconnected = false; FakeObserver.latest = this; }
  observe(root, options) { this.root = root; this.options = options; }
  disconnect() { this.disconnected = true; }
  trigger(records) { if (!this.disconnected) this.callback(records); }
}
const root = new FakeElement("root");
const existing = new FakeElement("existing", ["widget"]);
root.append(existing);
const document = {nodeType: 9, readyState: "complete", documentElement: root, querySelectorAll: selector => root.querySelectorAll(selector)};
const context = {window: {}, document, Element: FakeElement, MutationObserver: FakeObserver, fetch: async () => ({}), Headers, console};
vm.runInNewContext(fs.readFileSync(process.argv[2], "utf8"), context);
const calls = [];
const lifecycle = context.window.luma.mount(".widget", node => {
  calls.push("mount:" + node.name);
  return () => calls.push("unmount:" + node.name);
});
if (lifecycle.size !== 1 || calls.join(",") !== "mount:existing") throw new Error("initial mount failed");
const dynamic = new FakeElement("dynamic", ["widget"]);
root.append(dynamic);
FakeObserver.latest.trigger([{addedNodes:[dynamic], removedNodes:[]}]);
if (lifecycle.size !== 2 || calls.at(-1) !== "mount:dynamic") throw new Error("dynamic mount failed");
root.remove(dynamic);
FakeObserver.latest.trigger([{addedNodes:[], removedNodes:[dynamic]}]);
if (lifecycle.size !== 1 || calls.at(-1) !== "unmount:dynamic") throw new Error("dynamic cleanup failed");
const transient = new FakeElement("transient", ["widget"]);
root.append(transient); root.remove(transient);
FakeObserver.latest.trigger([{addedNodes:[transient], removedNodes:[transient]}]);
if (lifecycle.size !== 1 || calls.includes("mount:transient")) throw new Error("transient detached node should not mount");
const nested = new FakeElement("nested", ["widget"]);
const parent = new FakeElement("parent");
parent.append(nested);
root.append(parent);
FakeObserver.latest.trigger([{addedNodes:[parent], removedNodes:[]}]);
if (lifecycle.size !== 2 || calls.at(-1) !== "mount:nested") throw new Error("nested mount failed");
lifecycle.destroy();
if (lifecycle.active || lifecycle.size !== 0 || !FakeObserver.latest.disconnected) throw new Error("destroy failed");
if (calls.slice(-2).join(",") !== "unmount:nested,unmount:existing") throw new Error("destroy cleanup order failed");
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_browser_component_lifecycle_manual_refresh_and_validation(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-lifecycle-manual.cjs"
        harness.write_text(r"""
const fs = require("fs"), vm = require("vm");
class Node { constructor(match=false) { this.nodeType=1; this.match=match; this.children=[]; } matches(s) { return s===".x" && this.match; } querySelectorAll(s) { const a=[]; const walk=n=>n.children.forEach(c=>{if(c.matches(s))a.push(c);walk(c)});walk(this);return a; } }
const root=new Node(); const document={nodeType:9,readyState:"complete",querySelectorAll:s=>root.querySelectorAll(s)};
const context={window:{},document,Element:Node,fetch:async()=>({}),Headers}; vm.runInNewContext(fs.readFileSync(process.argv[2],"utf8"),context);
const luma=context.window.luma; let mounted=0,cleaned=0;
const handle=luma.mount(".x",()=>{mounted++;return ()=>cleaned++;},{root,observe:false});
const child=new Node(true);root.children.push(child);
if(handle.refresh()!==1 || mounted!==1)throw Error("manual refresh failed");
handle.refresh(); if(mounted!==1)throw Error("duplicate mount");
handle.destroy();if(cleaned!==1)throw Error("manual cleanup failed");
let threw=false;try{luma.mount(".x",()=>42,{root,observe:false})}catch(e){threw=true}
if(!threw)throw Error("invalid cleanup return was accepted");
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_browser_component_lifecycle_reports_errors_and_continues_cleanup(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-lifecycle-errors.cjs"
        harness.write_text(r"""
const fs=require("fs"),vm=require("vm");
class Node { constructor(name){this.nodeType=1;this.name=name;this.children=[];} matches(s){return s===".x";} querySelectorAll(s){const a=[];const walk=n=>n.children.forEach(c=>{if(c.matches(s))a.push(c);walk(c)});walk(this);return a;} contains(n){return n===this||this.children.some(c=>c.contains(n));} }
const root=new Node("root"), first=new Node("first"), second=new Node("second");root.children=[first,second];
const document={nodeType:9,readyState:"complete",documentElement:root,querySelectorAll:s=>root.querySelectorAll(s)};
const context={window:{},document,Element:Node,fetch:async()=>({}),Headers,console};vm.runInNewContext(fs.readFileSync(process.argv[2],"utf8"),context);
const errors=[],cleaned=[];
const handle=context.window.luma.mount(".x",node=>()=>{cleaned.push(node.name);if(node.name==="second")throw Error("cleanup issue");},{onError:(error,node,phase)=>errors.push([error.message,node.name,phase])});
handle.destroy();
if(cleaned.join(",")!=="second,first")throw Error("one failed cleanup blocked later cleanup");
if(errors.length!==1||errors[0].join(",")!=="cleanup issue,second,cleanup")throw Error("cleanup error was not reported");
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


    def test_browser_reactive_render_updates_multiple_targets_and_cleans_up(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-reactive-render.cjs"
        harness.write_text(r"""
const fs=require("fs"),vm=require("vm");
class FakeNode {
  constructor(type, text="") { this.nodeType=type; this.text=text; this.childNodes=[]; this.parentNode=null; this.ownerDocument=null; }
  appendChild(node) {
    if(node.nodeType===11) { for(const child of [...node.childNodes]) this.appendChild(child); node.childNodes=[]; return node; }
    if(node.parentNode) node.parentNode.removeChild(node);
    this.childNodes.push(node); node.parentNode=this; return node;
  }
  removeChild(node) { this.childNodes=this.childNodes.filter(x=>x!==node); node.parentNode=null; return node; }
  replaceChildren(...nodes) { for(const child of [...this.childNodes]) this.removeChild(child); nodes.forEach(n=>this.appendChild(n)); }
  cloneNode(deep=false) { const copy=new FakeNode(this.nodeType,this.text); copy.ownerDocument=this.ownerDocument; if(deep)this.childNodes.forEach(c=>copy.appendChild(c.cloneNode(true))); return copy; }
  get textContent() { return this.nodeType===3 ? this.text : this.childNodes.map(n=>n.textContent).join(""); }
}
class FakeElement extends FakeNode {
  constructor(name, classes=[]) { super(1); this.name=name; this.classes=new Set(classes); }
  matches(s) { return s===".out" && this.classes.has("out"); }
}
class FakeDocument {
  constructor() { this.targets=[]; this.currentScript=null; this.readyState="complete"; }
  createDocumentFragment() { const n=new FakeNode(11); n.ownerDocument=this; return n; }
  createTextNode(text) { const n=new FakeNode(3,text); n.ownerDocument=this; return n; }
  querySelectorAll(s) { return this.targets.filter(n=>n.matches(s)); }
}
const document=new FakeDocument(), first=new FakeElement("first",["out"]), second=new FakeElement("second",["out"]);
first.ownerDocument=second.ownerDocument=document; document.targets=[first,second];
const context={window:{},document,fetch:async()=>({}),Headers,console}; vm.runInNewContext(fs.readFileSync(process.argv[2],"utf8"),context);
const luma=context.window.luma, name=luma.state("A"), count=luma.state(1);
let renders=0;
const handle=luma.render(".out",[name,count,name],(n,c,again,target)=>{if(n!==again)throw Error("duplicate dependency value mismatch");renders++;return n+":"+c+":"+target.name;});
if(first.textContent!=="A:1:first"||second.textContent!=="A:1:second"||renders!==2)throw Error("initial or multi-target render failed");
name.set("<unsafe>");
if(first.textContent!=="<unsafe>:1:first"||second.textContent!=="<unsafe>:1:second"||renders!==4)throw Error("state render update or dependency deduplication failed");
count.update(v=>v+1);
if(first.textContent!=="<unsafe>:2:first"||second.textContent!=="<unsafe>:2:second")throw Error("multi-state update failed");
if(handle.targetCount!==2||!handle.active)throw Error("render handle metadata failed");
handle.destroy(); name.set("B");
if(first.textContent!=="<unsafe>:2:first"||handle.active)throw Error("destroy did not unsubscribe");
handle.destroy();
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_browser_reactive_render_is_safe_and_preserves_dom_on_error(self):
        import shutil, subprocess
        node=shutil.which("node")
        if not node: self.skipTest("Node.js is not installed")
        script=self.root/"luma-client.js"
        script.write_text(CLIENT_JS,encoding="utf-8")
        harness=self.root/"test-reactive-render-errors.cjs"
        harness.write_text(r"""
const fs=require("fs"),vm=require("vm");
class N { constructor(type,text=""){this.nodeType=type;this.text=text;this.childNodes=[];this.parentNode=null;this.ownerDocument=null;} appendChild(n){if(n.nodeType===11){[...n.childNodes].forEach(c=>this.appendChild(c));n.childNodes=[];return n;}if(n.parentNode)n.parentNode.removeChild(n);this.childNodes.push(n);n.parentNode=this;return n;} removeChild(n){this.childNodes=this.childNodes.filter(c=>c!==n);n.parentNode=null;} replaceChildren(...nodes){[...this.childNodes].forEach(n=>this.removeChild(n));nodes.forEach(n=>this.appendChild(n));} cloneNode(){return new N(this.nodeType,this.text);} get textContent(){return this.nodeType===3?this.text:this.childNodes.map(n=>n.textContent).join("");} }
class D {constructor(){this.currentScript=null;this.readyState="complete";this.target=new N(1);this.target.ownerDocument=this;}createDocumentFragment(){const n=new N(11);n.ownerDocument=this;return n;}createTextNode(t){const n=new N(3,t);n.ownerDocument=this;return n;}querySelectorAll(){return [this.target];}}
const document=new D(),context={window:{},document,fetch:async()=>({}),Headers,console};vm.runInNewContext(fs.readFileSync(process.argv[2],"utf8"),context);
const luma=context.window.luma,state=luma.state("safe"),errors=[];
const handle=luma.render(document.target,state,value=>{if(value==="bad")return {not:"a node"};return "<b>"+value+"</b>";},{onError:e=>errors.push(e.message)});
if(document.target.textContent!=="<b>safe</b>")throw Error("strings must render as text, not HTML");
state.set("bad");
if(document.target.textContent!=="<b>safe</b>"||errors.length!==1)throw Error("failed render should preserve old DOM and report error");
handle.refresh();
if(errors.length!==2)throw Error("manual refresh should report render error");
handle.destroy();
let invalid=false;try{luma.render(document.target,[],()=> "x")}catch(e){invalid=true;}
if(!invalid)throw Error("empty dependency list should be rejected");
""",encoding="utf-8")
        result=subprocess.run([node,str(harness),str(script)],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_registered_component_receives_props_and_children(self):
        self.write_app('function panel(props, children)\n return element("section", {class: "panel"}, [element("h2", {}, [props.title]), children])\nend\ncomponent("Panel", panel)\nfunction home(request)\n return page("Components", use_component("Panel", {title: "Reusable"}, [element("p", {}, ["Child content"])]))\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,200)
        self.assertIn('<section class="panel">',response.body)
        self.assertIn("<h2>Reusable</h2>",response.body)
        self.assertIn("<p>Child content</p>",response.body)

    def test_components_can_be_nested(self):
        self.write_app('function badge(props, children)\n return element("span", {class: "badge"}, [children])\nend\nfunction panel(props, children)\n return element("section", {}, [element("h2", {}, [props.title]), use_component("Badge", {}, children)])\nend\ncomponent("Badge", badge)\ncomponent("Panel", panel)\nfunction home(request)\n return page("Nested", use_component("Panel", {title: "Nested"}, ["Inside"]))\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,200)
        self.assertIn('<span class="badge">Inside</span>',response.body)

    def test_component_names_duplicates_and_unknown_names_are_rejected(self):
        self.write_app('function panel(props, children)\n return element("div", {}, children)\nend\ncomponent("bad-name", panel)')
        with self.assertRaises(Exception): LumaWebApp(self.root)
        self.write_app('function panel(props, children)\n return element("div", {}, children)\nend\ncomponent("Panel", panel)\ncomponent("Panel", panel)')
        with self.assertRaises(Exception): LumaWebApp(self.root)
        self.write_app('function home(request)\n return page("Missing", use_component("Missing"))\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,500)

    def test_component_nesting_limit_prevents_unbounded_recursion(self):
        self.write_app('function loop(props, children)\n return use_component("Loop", {}, children)\nend\ncomponent("Loop", loop)\nfunction home(request)\n return page("Loop", use_component("Loop"))\nend\nroute("/", home)')
        response=LumaWebApp(self.root,dev=True).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,500)
        self.assertIn("nesting limit",response.body.lower())

    def test_named_design_tokens_render_on_selected_theme(self):
        self.write_app('theme("ocean", {colors: {primary: "#1463ff", surface: "#ffffff"}, spacing: {small: "0.5rem", large: "2rem"}, radii: {card: "1rem"}, fonts: {body: "system-ui"}})\nfunction home(request)\n return page("Theme", element("main", {}, ["Hello"]), {theme: "ocean"})\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,200)
        self.assertIn('data-luma-theme="ocean"',response.body)
        self.assertIn('--luma-color-primary: #1463ff;',response.body)
        self.assertIn('--luma-space-large: 2rem;',response.body)
        self.assertIn('--luma-radius-card: 1rem;',response.body)

    def test_theme_validation_rejects_bad_names_groups_and_values(self):
        with self.assertRaises(ValueError): _theme_css("bad name", {"colors":{"primary":"red"}})
        with self.assertRaises(ValueError): _theme_css("default", {"unknown":{"x":"y"}})
        with self.assertRaises(ValueError): _theme_css("default", {"colors":{"primary":"red; } body { display:none"}})
        with self.assertRaises(ValueError): _theme_css("default", {"colors":{"primary":"url(https://evil.test)"}})
        with self.assertRaises(ValueError): _page_options({"theme":"bad theme"})

    def test_duplicate_theme_registration_is_rejected(self):
        self.write_app('theme("default", {colors: {primary: "blue"}})\ntheme("default", {colors: {primary: "red"}})\nfunction home(request)\n return page("Home", element("p", {}, ["ok"]))\nend\nroute("/", home)')
        with self.assertRaises(Exception): LumaWebApp(self.root)

    def test_element_supports_safe_object_inline_styles(self):
        markup=render(element("div", {"style":{"backgroundColor":"#102030","padding":"1rem","--accent":"orange"}}, ["Styled"]))
        self.assertIn('style="background-color: #102030; padding: 1rem; --accent: orange"',markup)
        with self.assertRaises(ValueError): _inline_style({"color":"red; position:fixed"})
        with self.assertRaises(ValueError): _inline_style({"background":"url(javascript:alert(1))"})
    def test_page_document_metadata_and_local_assets(self):
        self.write_app('function home(request)\n return page("Site", element("h1", {}, ["Hello"]), {lang: "nl", description: "A \\"great\\" site", theme_color: "#102030", body_class: "site-shell", favicon: "/favicon.svg", stylesheets: ["/site.css"], scripts: ["/app.js"]})\nend\nroute("/", home)')
        response=LumaWebApp(self.root).dispatch("GET","/",{},b"")
        self.assertEqual(response.status,200)
        self.assertIn('<html lang="nl">',response.body)
        self.assertIn('name="description" content="A &quot;great&quot; site"',response.body)
        self.assertIn('name="theme-color" content="#102030"',response.body)
        self.assertIn('<body class="site-shell">',response.body)
        self.assertIn('href="/favicon.svg"',response.body)
        self.assertIn('href="/site.css"',response.body)
        self.assertIn('src="/app.js" defer',response.body)

    def test_page_options_reject_remote_assets_and_unknown_keys(self):
        with self.assertRaises(ValueError): _page_options({"scripts":["https://example.com/app.js"]})
        with self.assertRaises(ValueError): _page_options({"favicon":"//example.com/icon.svg"})
        with self.assertRaises(ValueError): _page_options({"unknown":"value"})
        with self.assertRaises(ValueError): _page_options({"lang":"<script>"})


    def test_head_falls_back_to_get_and_preserves_route_method(self):
        self.write_app("""
function get_page(request)
    return json({method: request.method, route_method: request.route_method})
end
route("/resource", get_page)
""")
        app = LumaWebApp(self.root)
        response = app.dispatch("HEAD", "/resource", {}, b"")
        data = json.loads(response.body)
        self.assertEqual(data, {"method": "HEAD", "route_method": "GET"})

    def test_explicit_head_route_takes_precedence(self):
        self.write_app("""
function get_page(request)
    return json({selected: "get"})
end
function head_page(request)
    return json({selected: "head", route_method: request.route_method})
end
route("/resource", get_page)
route("/resource", "HEAD", head_page)
""")
        response = LumaWebApp(self.root).dispatch("HEAD", "/resource", {}, b"")
        self.assertEqual(json.loads(response.body), {"selected": "head", "route_method": "HEAD"})

    def test_options_auto_response_and_allow_header(self):
        self.write_app("""
function get_page(request)
    return "ok"
end
route("/resource", get_page)
""")
        response = LumaWebApp(self.root).dispatch("OPTIONS", "/resource", {}, b"")
        self.assertEqual(response.status, 204)
        self.assertEqual(response.body, "")
        self.assertEqual(response.headers["Allow"], "GET, HEAD, OPTIONS")

    def test_method_mismatch_returns_405_before_csrf_validation(self):
        self.write_app("""
function get_page(request)
    return "ok"
end
route("/resource", get_page)
""")
        response = LumaWebApp(self.root).dispatch("POST", "/resource", {}, b"")
        self.assertEqual(response.status, 405)
        self.assertEqual(response.headers["Allow"], "GET, HEAD, OPTIONS")

    def test_unknown_path_remains_404(self):
        self.write_app("""
function get_page(request)
    return "ok"
end
route("/resource", get_page)
""")
        self.assertEqual(LumaWebApp(self.root).dispatch("GET", "/missing", {}, b"").status, 404)
        self.assertEqual(LumaWebApp(self.root).dispatch("OPTIONS", "/missing", {}, b"").status, 404)

    def test_head_http_response_suppresses_body_but_keeps_content_length(self):
        self.write_app("""
function get_page(request)
    return "Hello from LUMA"
end
route("/resource", get_page)
""")
        response = LumaWebApp(self.root).dispatch("HEAD", "/resource", {}, b"")

        class FakeHandler:
            def __init__(self):
                self.wfile = io.BytesIO()
                self.headers = []
                self.status = None
            def send_response(self, status):
                self.status = status
            def send_header(self, name, value):
                self.headers.append((name, value))
            def end_headers(self):
                pass

        handler = FakeHandler()
        _send_http_response(handler, response, "HEAD")
        self.assertEqual(handler.status, 200)
        self.assertEqual(handler.wfile.getvalue(), b"")
        self.assertIn(("Content-Length", str(len(b"Hello from LUMA"))), handler.headers)
        self.assertTrue(any(name == "Set-Cookie" and value.startswith("luma_csrf=") for name, value in handler.headers))

    def test_http_response_helper_writes_body_for_get(self):
        class FakeHandler:
            def __init__(self):
                self.wfile = io.BytesIO()
                self.headers = []
                self.status = None
            def send_response(self, status):
                self.status = status
            def send_header(self, name, value):
                self.headers.append((name, value))
            def end_headers(self):
                pass

        handler = FakeHandler()
        response = Response("hello")
        _send_http_response(handler, response, "GET")
        self.assertEqual(handler.wfile.getvalue(), b"hello")


    def test_explicit_options_route_takes_precedence(self):
        self.write_app("""
function get_page(request)
    return "get"
end
function options_page(request)
    return "custom options"
end
route("/resource", get_page)
route("/resource", "OPTIONS", options_page)
""")
        response = LumaWebApp(self.root).dispatch("OPTIONS", "/resource", {}, b"")
        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, "custom options")

    def test_static_head_options_and_method_mismatch(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "site.css").write_text("body { color: black; }")
        app = LumaWebApp(self.root)
        head = app.dispatch("HEAD", "/site.css", {}, b"")
        options = app.dispatch("OPTIONS", "/site.css", {}, b"")
        post = app.dispatch("POST", "/site.css", {}, b"")
        self.assertEqual(head.status, 200)
        self.assertEqual(head.body, "body { color: black; }")
        self.assertEqual(options.status, 204)
        self.assertEqual(options.headers["Allow"], "GET, HEAD, OPTIONS")
        self.assertEqual(post.status, 405)


    def test_static_assets_include_etag_last_modified_and_cache_control(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "asset.txt").write_text("cache me")
        response = LumaWebApp(self.root).dispatch("GET", "/asset.txt", {}, b"")
        self.assertEqual(response.status, 200)
        self.assertTrue(response.headers["ETag"].startswith('"'))
        self.assertTrue(response.headers["ETag"].endswith('"'))
        self.assertIn("Last-Modified", response.headers)
        self.assertEqual(response.headers["Cache-Control"], "public, max-age=3600")

    def test_if_none_match_returns_304_for_strong_weak_and_wildcard_tags(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "asset.txt").write_text("cache me")
        app = LumaWebApp(self.root)
        first = app.dispatch("GET", "/asset.txt", {}, b"")
        etag = first.headers["ETag"]
        for value in (etag, "W/" + etag, "*"):
            with self.subTest(value=value):
                response = app.dispatch("GET", "/asset.txt", {"If-None-Match": value}, b"")
                self.assertEqual(response.status, 304)
                self.assertEqual(response.body, "")
                self.assertEqual(response.headers["ETag"], etag)
                self.assertIn("Last-Modified", response.headers)

    def test_if_none_match_takes_precedence_over_if_modified_since(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "asset.txt").write_text("cache me")
        app = LumaWebApp(self.root)
        response = app.dispatch(
            "GET", "/asset.txt",
            {"If-None-Match": '"not-the-current-tag"', "If-Modified-Since": "Wed, 21 Oct 2099 07:28:00 GMT"},
            b"",
        )
        self.assertEqual(response.status, 200)

    def test_if_modified_since_returns_304_and_ignores_invalid_dates(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "asset.txt").write_text("cache me")
        app = LumaWebApp(self.root)
        first = app.dispatch("GET", "/asset.txt", {}, b"")
        modified = first.headers["Last-Modified"]
        unchanged = app.dispatch("GET", "/asset.txt", {"If-Modified-Since": modified}, b"")
        invalid = app.dispatch("GET", "/asset.txt", {"If-Modified-Since": "not a date"}, b"")
        self.assertEqual(unchanged.status, 304)
        self.assertEqual(invalid.status, 200)

    def test_static_etag_changes_when_file_content_changes(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        asset = self.root / "public" / "asset.txt"
        asset.write_text("first version")
        app = LumaWebApp(self.root)
        first = app.dispatch("GET", "/asset.txt", {}, b"")
        asset.write_text("second version")
        second = app.dispatch("GET", "/asset.txt", {}, b"")
        self.assertNotEqual(first.headers["ETag"], second.headers["ETag"])

    def test_304_response_does_not_send_content_length(self):
        self.write_app("""
function home(request)
    return "ok"
end
route("/", home)
""")
        (self.root / "public" / "asset.txt").write_text("cache me")
        app = LumaWebApp(self.root)
        first = app.dispatch("GET", "/asset.txt", {}, b"")
        response = app.dispatch("GET", "/asset.txt", {"If-None-Match": first.headers["ETag"]}, b"")

        class FakeHandler:
            def __init__(self):
                self.wfile = io.BytesIO()
                self.headers = []
            def send_response(self, status):
                self.status = status
            def send_header(self, name, value):
                self.headers.append((name, value))
            def end_headers(self):
                pass

        handler = FakeHandler()
        _send_http_response(handler, response, "GET")
        self.assertEqual(handler.status, 304)
        self.assertFalse(any(name == "Content-Length" for name, _ in handler.headers))
        self.assertEqual(handler.wfile.getvalue(), b"")

if __name__=="__main__": unittest.main()
