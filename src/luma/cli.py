from __future__ import annotations
import argparse
import sys
from pathlib import Path
from . import __version__
from .lexer import lex
from .parser import parse
from .interpreter import Interpreter
from .errors import LumaError

def compile_source(source: str, filename: str = "<source>"):
    return parse(lex(source, filename), source, filename)

def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "web":
        from .web import main as web_main
        return web_main(argv[1:])
    parser=argparse.ArgumentParser(prog="luma",description="LUMA — Code should read like thought.")
    parser.add_argument("command_or_file",nargs="?")
    parser.add_argument("file",nargs="?")
    parser.add_argument("--version",action="store_true")
    args=parser.parse_args(argv)
    if args.version or args.command_or_file=="version":
        print(f"LUMA {__version__}");return 0
    if args.command_or_file in ("run","check"):
        command=args.command_or_file; filename=args.file
    else:
        command="run"; filename=args.command_or_file
    if not filename: parser.print_help();return 0
    path=Path(filename)
    try:
        source=path.read_text(encoding="utf-8")
        program=compile_source(source,str(path))
        if command=="run":Interpreter(source=source,filename=str(path)).run(program)
        return 0
    except (OSError,LumaError) as exc:
        print(str(exc),file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
