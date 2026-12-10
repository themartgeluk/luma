from __future__ import annotations
import json, os, tempfile, unittest
from pathlib import Path
from luma.app import init_project, build_project, package_project, project_config
from luma.errors import RuntimeLumaError
from luma.interpreter import Interpreter
from luma.lexer import lex
from luma.parser import parse
from luma.ui import Component, State, UIRuntime, UIError, component, PersistentStore, WindowSpec, TkRenderer

class LumaUITests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def make_interpreter(self,source,backend="mock"):
        interp=Interpreter(source=source,filename=str(self.root/"src/main.luma"))
        runtime=UIRuntime(interp,self.root,backend=backend)
        program=parse(lex(source,str(self.root/"src/main.luma")),source,str(self.root/"src/main.luma"))
        return interp,runtime,program
    def test_component_creation_and_layout(self):
        tree=component("column",[component("heading","Hello"),component("row",[component("label","A"),component("button","Go",object())])])
        self.assertEqual(tree.kind,"column")
        self.assertEqual(tree.children[1].kind,"row")
        self.assertEqual(tree.children[1].children[1].kind,"button")
    def test_reactive_state_notifies_subscribers(self):
        state=State(1);seen=[];state.subscribe(seen.append);state.set(2);state.set(3)
        self.assertEqual(seen,[1,2,3])
    def test_event_calls_luma_function_and_updates_state(self):
        source='''let count = state(0)
function increment()
    count.update(count.value + 1)
end
show(window({title: "Test"}, column([
    label("Count: ", count),
    button("Add", increment)
])))
'''
        interp,runtime,program=self.make_interpreter(source)
        interp.run(program)
        buttons=runtime.last_renderer.find("button")
        self.assertEqual(len(buttons),1)
        runtime.last_renderer.click(buttons[0])
        self.assertEqual(interp.globals.get("count").value,1)
    def test_event_handler_errors_are_reported(self):
        source='''function fail()
    say missing_value
end
show(window({}, column([button("Fail", fail)])))
'''
        interp,runtime,program=self.make_interpreter(source);interp.run(program)
        with self.assertRaises(RuntimeLumaError):runtime.last_renderer.click(runtime.last_renderer.find("button")[0])
        self.assertTrue(runtime.last_renderer.errors)
    def test_navigation_changes_mock_root(self):
        source='show(window({}, column([label("Home")])))'
        interp,runtime,program=self.make_interpreter(source);interp.run(program)
        screen=component("column",[component("heading","Settings")])
        runtime.navigate("settings",screen)
        self.assertIs(runtime.last_renderer.root.component,screen)
    def test_storage_persists_json(self):
        store=PersistentStore(self.root,"items.json")
        self.assertEqual(store.load([]),[])
        store.save([{"title":"Test","done":False}])
        self.assertEqual(store.load([]),[{"title":"Test","done":False}])
        with self.assertRaises(UIError):PersistentStore(self.root,"../escape.json")
    def test_app_init_build_and_package(self):
        project=self.root/"demo"
        init_project(project,"demo")
        root,data,entry=project_config(project)
        self.assertTrue(entry.is_file())
        self.assertTrue((project/"src/screens").is_dir())
        self.assertTrue((project/"src/components").is_dir())
        self.assertTrue((project/"assets/icons").is_dir())
        dependency=project/".luma"/"packages"/"greeting"/"1.0.0"/"src"
        dependency.mkdir(parents=True)
        (dependency/"main.luma").write_text('say "hello"')
        built=build_project(project)
        self.assertTrue((built/"src/main.luma").is_file())
        self.assertTrue((built/".luma/packages/greeting/1.0.0/src/main.luma").is_file())
        archive=package_project(project)
        self.assertTrue(archive.is_file())
        import zipfile
        with zipfile.ZipFile(archive) as z:self.assertIn("demo/src/main.luma",z.namelist())
    def test_app_project_entry_path_is_confined(self):
        project=init_project(self.root/"safe","safe")
        manifest=project/"luma.toml"
        manifest.write_text('[project]\nname="safe"\nentry-point="../outside.luma"\n')
        with self.assertRaises(UIError):project_config(project)
    def test_examples_parse_and_build_component_trees_headlessly(self):
        repo=Path(__file__).parent.parent
        for name in ("calculator","notes","task-manager"):
            project=repo/"examples"/"ui"/name
            source=(project/"src/main.luma").read_text(encoding="utf-8")
            interpreter=Interpreter(source=source,filename=str(project/"src/main.luma"))
            runtime=UIRuntime(interpreter,project,backend="mock")
            interpreter.run(parse(lex(source,str(project/"src/main.luma")),source,str(project/"src/main.luma")))
            self.assertIsNotNone(runtime.last_renderer,name)
            self.assertTrue(runtime.last_renderer.find("button"),name)
    def test_list_view_reacts_to_data_and_filter_state(self):
        source='''let tasks = state([{title: "Active", done: false}, {title: "Done", done: true}])
let filter = state("all")
function render_task(task)
    return label(task.title)
end
show(window({}, column([list_view(tasks, render_task, {filter: filter})])))
'''
        interp,runtime,program=self.make_interpreter(source)
        interp.run(program)
        self.assertEqual(len(runtime.last_renderer.find("label")),2)
        interp.globals.get("filter").set("active")
        self.assertEqual(len(runtime.last_renderer.find("label")),1)
        interp.globals.get("tasks").set([{"title":"Another","done":False},{"title":"Finished","done":True}])
        self.assertEqual(len(runtime.last_renderer.find("label")),1)
        interp.globals.get("filter").set("completed")
        self.assertEqual(len(runtime.last_renderer.find("label")),1)
    def _run_example(self,name):
        import shutil
        source_project=Path(__file__).parent.parent/"examples"/"ui"/name
        project=self.root/name
        shutil.copytree(source_project,project)
        source=(project/"src/main.luma").read_text(encoding="utf-8")
        interpreter=Interpreter(source=source,filename=str(project/"src/main.luma"))
        runtime=UIRuntime(interpreter,project,backend="mock")
        interpreter.run(parse(lex(source,str(project/"src/main.luma")),source,str(project/"src/main.luma")))
        return project,interpreter,runtime
    @staticmethod
    def _click_label(renderer,kind,label):
        widget=next(w for w in renderer.find(kind) if w.component.props.get("value")==label)
        renderer.click(widget)
    def test_calculator_buttons_perform_arithmetic(self):
        project,interp,runtime=self._run_example("calculator")
        self._click_label(runtime.last_renderer,"button","4")
        self._click_label(runtime.last_renderer,"button","+")
        self._click_label(runtime.last_renderer,"button","5")
        self._click_label(runtime.last_renderer,"button","=")
        self.assertEqual(interp.globals.get("display").value,"9")
    def test_notes_create_edit_delete_and_persist(self):
        project,interp,runtime=self._run_example("notes")
        interp.globals.get("draft").set("First note")
        self._click_label(runtime.last_renderer,"button","Save note")
        self.assertEqual(interp.globals.get("notes").value,["First note"])
        self.assertTrue((project/"data/notes.json").is_file())
        self._click_label(runtime.last_renderer,"button","Edit")
        interp.globals.get("draft").set("Edited note")
        self._click_label(runtime.last_renderer,"button","Save note")
        self.assertEqual(interp.globals.get("notes").value,["Edited note"])
        self._click_label(runtime.last_renderer,"button","Delete")
        self.assertEqual(interp.globals.get("notes").value,[])
    def test_task_manager_add_complete_filter_remove_and_persist(self):
        project,interp,runtime=self._run_example("task-manager")
        interp.globals.get("draft").set("Ship LUMA")
        self._click_label(runtime.last_renderer,"button","Add")
        tasks=interp.globals.get("tasks")
        self.assertEqual(tasks.value[0]["title"],"Ship LUMA")
        task_id=tasks.value[0]["id"]
        toggle=next(w for w in runtime.last_renderer.find("button") if w.component.callback_args==[task_id])
        runtime.last_renderer.click(toggle)
        self.assertTrue(tasks.value[0]["done"])
        interp.globals.get("filter").set("completed")
        self.assertEqual(len(runtime.last_renderer.find("label")),1)
        remove=next(w for w in runtime.last_renderer.find("button") if w.component.props.get("value")=="Remove")
        runtime.last_renderer.click(remove)
        self.assertEqual(tasks.value,[])
        self.assertTrue((project/"data/tasks.json").is_file())
    @unittest.skipUnless(os.environ.get("DISPLAY"),"requires an X display (run under xvfb-run)")
    def test_tk_renderer_creates_window_and_dispatches_luma_event(self):
        source='''let count = state(0)
function increment()
    count.update(count.value + 1)
end
'''
        interpreter=Interpreter(source=source,filename="tk-test.luma")
        UIRuntime(interpreter,self.root,backend="tk")
        interpreter.run(parse(lex(source,"tk-test.luma"),source,"tk-test.luma"))
        state=interpreter.globals.get("count")
        tree=component("column",[
            component("label","Count: ",state),
            component("button","Add",interpreter.globals.get("increment"))
        ])
        renderer=TkRenderer(interpreter,self.root)
        root=renderer.render(WindowSpec({"title":"LUMA UI test","width":360,"height":240},tree))
        try:
            root.update()
            from tkinter import ttk
            def walk(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from walk(child)
            widgets=list(walk(root))
            button=next(w for w in widgets if isinstance(w,ttk.Button))
            button.invoke()
            root.update()
            self.assertEqual(state.value,1)
            label=next(w for w in widgets if isinstance(w,ttk.Label))
            self.assertEqual(label.cget("text"),"Count: 1")
            self.assertEqual(root.title(),"LUMA UI test")
        finally:
            root.destroy()
    def test_ui_storage_component_rejects_non_component_children(self):
        with self.assertRaises(UIError):component("column",[State(1)])

if __name__=="__main__":unittest.main()
