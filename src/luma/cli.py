from __future__ import annotations
import argparse, sys, subprocess
from pathlib import Path
from . import __version__
from .lexer import lex
from .parser import parse
from .interpreter import Interpreter
from .errors import LumaError
from .type_checker import check_program

def compile_source(source: str, filename: str = "<source>"):
    return parse(lex(source, filename), source, filename)

def _entry_point():
    config=Path("luma.toml")
    if config.is_file():
        try: import tomllib
        except ImportError: import tomli as tomllib
        data=tomllib.loads(config.read_text(encoding="utf-8"))
        return data.get("project",{}).get("entry-point","src/main.luma")
    return None

def main(argv: list[str] | None = None) -> int:
    if argv is None: argv=sys.argv[1:]
    if argv and argv[0] == "update":
        from .setup_manager import update_command
        return update_command(argv[1:])
    try:
        from .setup_manager import check_for_update_notice
        available_update = check_for_update_notice()
        if available_update:
            print(f"There is a new LUMA update available: {available_update}")
            print("Run `luma update` to install it.")
    except (OSError, ValueError):
        pass
    if Path(sys.argv[0]).stem.lower() == "lpm":
        from .package_manager import main as package_main
        return package_main(argv)
    if argv and argv[0]=="package":
        from .package_manager import main as package_main
        return package_main(argv[1:])
    if argv and argv[0]=="setup":
        from .setup_manager import main as setup_main
        return setup_main(argv[1:])
    if argv and argv[0]=="doctor":
        from .setup_manager import doctor
        return doctor()
    if argv and argv[0]=="app":
        from .app import main as app_main
        return app_main(argv[1:])
    if argv and argv[0]=="game":
        from .game import main as game_main
        return game_main(argv[1:])
    if argv and argv[0]=="studio":
        try:
            from .studio import main as studio_main
        except ImportError:
            print("LUMA Studio is not included in this portable distribution. Install the optional studio extra in a Python environment.", file=sys.stderr)
            return 1
        return studio_main(argv[1:])
    if argv and argv[0]=="web":
        from .web import main as web_main
        return web_main(argv[1:])
    if argv and argv[0]=="ai":
        from .ai_cli import main as ai_main
        return ai_main(argv[1:])
    if argv and argv[0]=="server":
        from .server import main as server_main
        return server_main(argv[1:])
    if argv and argv[0] in ("fmt","lint","lsp","docs","debug"):
        from .tooling import main as tooling_main
        return tooling_main(argv)
    if argv and argv[0]=="clean":
        from .compiler import clean_build
        clean_build(); print("Cleaned dist/"); return 0
    if argv and argv[0]=="build":
        parser=argparse.ArgumentParser(prog="luma build",description="Compile LUMA to a native executable.")
        parser.add_argument("file",nargs="?");parser.add_argument("--release",action="store_true");parser.add_argument("--debug",action="store_true")
        parser.add_argument("--target",choices=("native",),default="native");parser.add_argument("-o","--output")
        args=parser.parse_args(argv[1:]);filename=args.file or _entry_point()
        if not filename: parser.error("provide a .luma file or configure [project].entry-point in luma.toml")
        try:
            from .compiler import compile_file, CompileError
            output=compile_file(filename,args.output,"release" if args.release else "debug",args.target)
            print(f"Built {output}");return 0
        except (OSError,LumaError,CompileError) as exc:
            print(str(exc),file=sys.stderr);return 1
    parser=argparse.ArgumentParser(prog="luma",description="LUMA — Code should read like thought.")
    parser.add_argument("command_or_file",nargs="?");parser.add_argument("file",nargs="?")
    parser.add_argument("--version",action="store_true");parser.add_argument("-q","--quiet",action="store_true");parser.add_argument("-v","--verbose",action="store_true")
    args=parser.parse_args(argv)
    if args.version or args.command_or_file=="version":
        from .setup_manager import version_string
        print(version_string());return 0
    if args.command_or_file=="help":
        parser.print_help();print("\nCommands: run, check, fmt, lint, test, build, clean, debug, docs, web, server, ai, app, game, studio, package (lpm), setup, update, doctor, version");return 0
    if not args.command_or_file:
        from .repl import run_repl
        return run_repl()
    command=args.command_or_file;filename=args.file
    if command not in ("run","check","test"):command="run";filename=args.command_or_file
    if command=="test":return subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v" if args.verbose else "-q"]).returncode
    if command=="run" and not filename:filename=_entry_point()
    if command=="run" and filename and not Path(filename).exists() and not filename.endswith(".luma"):
        from .compiler import run_executable, CompileError
        try:return run_executable(filename)
        except CompileError as exc:print(str(exc),file=sys.stderr);return 1
    if not filename:parser.error(f"{command} requires a file")
    path=Path(filename)
    try:
        source=path.read_text(encoding="utf-8");program=compile_source(source,str(path))
        check_program(program, filename=str(path), source=source)
        if command=="run":Interpreter(source=source,filename=str(path)).run(program)
        elif not args.quiet:print(f"OK: {path}")
        return 0
    except (OSError,LumaError) as exc:print(str(exc),file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
