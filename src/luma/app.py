"""LUMA UI application project commands."""
from __future__ import annotations
import argparse,shutil,sys,zipfile
from pathlib import Path
try:import tomllib
except ImportError:import tomli as tomllib
from .errors import LumaError
from .ui import UIRuntime,UIError
from .lexer import lex
from .parser import parse
from .interpreter import Interpreter

def project_config(root):
    root=Path(root).resolve();manifest=root/"luma.toml"
    if not manifest.is_file():raise UIError(f"No luma.toml found in {root}. Run luma app init first.")
    data=tomllib.loads(manifest.read_text(encoding="utf-8"));entry=data.get("project",{}).get("entry-point","src/main.luma")
    path=(root/entry).resolve()
    try:path.relative_to(root)
    except ValueError:raise UIError("project entry-point must remain inside the application directory")
    if not path.is_file():raise UIError(f"Application entry point not found: {entry}")
    return root,data,path

def init_project(path,name=None):
    root=Path(path).resolve();name=name or root.name.lower().replace(" ","-")
    if root.exists() and any(root.iterdir()):raise UIError(f"Directory is not empty: {root}")
    (root/"src").mkdir(parents=True,exist_ok=True);(root/"assets"/"images").mkdir(parents=True,exist_ok=True);(root/"data").mkdir(parents=True,exist_ok=True)
    (root/"luma.toml").write_text(f'[project]\nname = "{name}"\nversion = "1.0.0"\nentry-point = "src/main.luma"\n\n[ui]\nbackend = "tk"\n',encoding="utf-8")
    (root/"src/main.luma").write_text('''let clicks = state(0)
function add_one()
    clicks.update(clicks.value + 1)
end
let main_window = window({title: "My LUMA App", width: 800, height: 520, theme: "light"}, column([
    heading("Welcome to LUMA UI", {size: 28}),
    label("A graphical application written in LUMA."),
    label("Button clicks: ", clicks),
    button("Add one", add_one)
]))
show(main_window)
''',encoding="utf-8")
    (root/"README.md").write_text(f"# {name}\n\nA LUMA UI application. Install LUMA and Python with Tcl/Tk support, then run luma app dev.\n",encoding="utf-8")
    return root

def run_project(path,dev=False,backend="tk"):
    root,data,entry=project_config(path);source=entry.read_text(encoding="utf-8")
    interpreter=Interpreter(source=source,filename=str(entry));UIRuntime(interpreter,root,backend=backend,dev=dev)
    interpreter.run(parse(lex(source,str(entry)),source,str(entry)));return 0

def build_project(path,output=None):
    root,data,entry=project_config(path);project_name=data.get("project",{}).get("name",root.name)
    destination=Path(output).resolve() if output else (root/"dist"/project_name).resolve()
    if destination==root or (root in destination.parents and (root/"dist") not in destination.parents):
        raise UIError("build output cannot overwrite the source project; use its dist/ directory")
    if destination.exists():shutil.rmtree(destination)
    destination.mkdir(parents=True)
    for part in ("luma.toml","README.md","src","assets","data","luma.lock"):
        source=root/part
        if source.is_dir():shutil.copytree(source,destination/part,ignore=shutil.ignore_patterns("__pycache__",".DS_Store"))
        elif source.is_file():shutil.copy2(source,destination/part)
    installed=root/".luma"/"packages"
    if installed.is_dir():shutil.copytree(installed,destination/".luma"/"packages",ignore=shutil.ignore_patterns("__pycache__"))
    (destination/"BUILD-INFO.txt").write_text("LUMA UI source bundle. Requires LUMA 0.8+ and a Python installation with Tcl/Tk. This is not a standalone native executable.\n",encoding="utf-8")
    return destination

def package_project(path,output=None):
    root,data,_=project_config(path);built=build_project(root)
    archive=Path(output).resolve() if output else root/"dist"/(data.get("project",{}).get("name",root.name)+".zip")
    archive.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for file in sorted(built.rglob("*")):
            if file.is_file():z.write(file,file.relative_to(built.parent))
    return archive

def main(argv=None):
    parser=argparse.ArgumentParser(prog="luma app",description="Create and run LUMA UI applications.")
    sub=parser.add_subparsers(dest="action",required=True)
    init=sub.add_parser("init");init.add_argument("path",nargs="?",default="my-app");init.add_argument("--name")
    for action in ("dev","run"):
        cmd=sub.add_parser(action);cmd.add_argument("path",nargs="?",default=".")
    build=sub.add_parser("build");build.add_argument("path",nargs="?",default=".");build.add_argument("-o","--output")
    package=sub.add_parser("package");package.add_argument("path",nargs="?",default=".");package.add_argument("-o","--output")
    args=parser.parse_args(argv)
    try:
        if args.action=="init":print(f"Created LUMA app at {init_project(args.path,args.name)}")
        elif args.action in ("dev","run"):return run_project(args.path,args.action=="dev")
        elif args.action=="build":print(f"Built LUMA app bundle: {build_project(args.path,args.output)}")
        elif args.action=="package":print(f"Packaged LUMA app: {package_project(args.path,args.output)}")
        return 0
    except (OSError,ValueError,UIError,LumaError) as exc:
        print(str(exc),file=sys.stderr);return 1
