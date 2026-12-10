import argparse
import sys
from pathlib import Path
from . import __version__
from .lexer import lex
from .parser import parse
from .interpreter import Interpreter
from .errors import LumaError

def compile_source(source):
    return parse(lex(source))

def main(argv=None):
    parser = argparse.ArgumentParser(prog="luma", description="LUMA — A language built for clarity.")
    parser.add_argument("file", nargs="?")
    parser.add_argument("command", nargs="?", choices=("run", "check", "version"))
    parser.add_argument("--version", action="store_true")
    args = parser.parse_args(argv)
    if args.version or args.command == "version":
        print(f"LUMA {__version__}")
        return 0
    if not args.file:
        parser.print_help()
        return 0
    path = Path(args.file)
    try:
        source = path.read_text(encoding="utf-8")
        program = compile_source(source)
        if args.command != "check":
            Interpreter().run(program)
        return 0
    except (OSError, LumaError) as exc:
        print(f"luma: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
