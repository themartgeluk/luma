from __future__ import annotations
import argparse, sys, subprocess
from pathlib import Path
from . import __version__
from .lexer import lex
from .parser import parse
from .interpreter import Interpreter
from .errors import LumaError

def compile_source(source: str, filename: str = "<source>"):
    return parse(lex(source, filename), source, filename)

def main(argv: list[str] | None = None) -> int:
    if argv is None: argv=sys.argv[1:]
    if argv and argv[0]=="web":
        from .web import main as web_main
        return web_main(argv[1:])
    if argv and argv[0] in ("fmt","lint","lsp","docs","debug"):
        from .tooling import main as tooling_main
        return tooling_main(argv)
    parser=argparse.ArgumentParser(prog="luma",description="LUMA — Code should read like thought.")
    parser.add_argument("command_or_file",nargs="?");parser.add_argument("file",nargs="?")
    parser.add_argument("--version",action="store_true");parser.add_argument("-q","--quiet",action="store_true");parser.add_argument("-v","--verbose",action="store_true")
    args=parser.parse_args(argv)
    if args.version or args.command_or_file=="version":
        print(f"LUMA {__version__}");return 0
    if args.command_or_file=="help" or not args.command_or_file:
        parser.print_help();print("\nCommands: run, check, fmt, lint, test, build, debug, docs, web, version");return 0
    command=args.command_or_file
    filename=args.file
    if command not in ("run","check","test","build"):command="run";filename=args.command_or_file
    if command=="test":
        result=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v" if args.verbose else "-q"])
        return result.returncode
    if command=="build":
        from .tooling import discover_files
        files=discover_files(["."]);errors=[]
        for path in files:
            try:compile_source(path.read_text(encoding="utf-8"),str(path))
            except (OSError,LumaError) as exc:errors.append(str(exc))
        if errors:
            print("\n".join(errors),file=sys.stderr);return 1
        if not args.quiet:print(f"LUMA build: validated {len(files)} source file(s).")
        return 0
    if command=="run" and not filename and Path("luma.toml").is_file():
        try:
            import tomllib
        except ImportError:
            import tomli as tomllib
        data=tomllib.loads(Path("luma.toml").read_text(encoding="utf-8"))
        filename=data.get("project",{}).get("entry-point","src/main.luma")
    if not filename:parser.error(f"{command} requires a file")
    path=Path(filename)
    try:
        source=path.read_text(encoding="utf-8");program=compile_source(source,str(path))
        if command=="run":Interpreter(source=source,filename=str(path)).run(program)
        elif not args.quiet:print(f"OK: {path}")
        return 0
    except (OSError,LumaError) as exc:
        print(str(exc),file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
