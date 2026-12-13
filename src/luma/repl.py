from __future__ import annotations

from collections.abc import Callable

from .ast_nodes import ExprStmt
from .errors import LumaError
from .interpreter import Interpreter
from .lexer import lex
from .parser import parse


BANNER = """LUMA 1.3.0 — Interactive mode
Code should read like thought.
Type help for help, or quit to exit.
"""


def _block_depth(source: str) -> int:
    """Return the number of open multiline language blocks in source."""
    opening = {"IF", "FUNCTION", "REPEAT", "WHILE", "STRUCT", "ENUM", "INTERFACE", "MATCH", "TRY"}
    depth = 0
    try:
        for token in lex(source, "<repl>"):
            if token.kind in opening:
                depth += 1
            elif token.kind == "END":
                depth = max(0, depth - 1)
    except LumaError:
        # Let the real parser display lexical errors once the user submits.
        return 0
    return depth


def run_repl(
    input_fn: Callable[[str], str] = input,
    output: Callable[[object], None] = print,
    *,
    banner: bool = True,
) -> int:
    """Run a persistent interactive LUMA session."""
    interpreter = Interpreter(output=output, input_fn=input_fn, filename="<repl>")
    if banner:
        output(BANNER.rstrip())

    pending: list[str] = []
    while True:
        prompt = "...> " if pending else "luma> "
        try:
            line = input_fn(prompt)
        except (EOFError, KeyboardInterrupt):
            if pending:
                pending.clear()
                output("")
                output("Input cancelled.")
                continue
            output("")
            output("Goodbye!")
            return 0

        command = line.strip().lower()
        if not pending and command in {"exit", "quit", ":quit", ":exit"}:
            output("Goodbye!")
            return 0
        if not pending and command in {"help", ":help", "?"}:
            output("LUMA interactive help")
            output("Enter LUMA statements or expressions. Variables persist between commands.")
            output("Use multiple lines for blocks ending in 'end'.")
            output("Commands: help, clear, quit, exit. A leading ':' is optional.")
            continue
        if not pending and command in {"clear", ":clear"}:
            # Emit ANSI clear-screen control only for the real terminal printer.
            if output is print:
                output("\033[2J\033[H")
            continue
        if not command and not pending:
            continue

        pending.append(line)
        source = "\n".join(pending)
        if _block_depth(source) > 0:
            continue
        pending.clear()

        try:
            program = parse(lex(source, "<repl>"), source, "<repl>")
            expression = None
            if program.statements and isinstance(program.statements[-1], ExprStmt):
                expression = program.statements.pop().expression
            interpreter.source = source
            interpreter.filename = "<repl>"
            interpreter.run(program)
            if expression is not None:
                value = interpreter.evaluate(expression)
                if value is not None:
                    output(interpreter.to_text(value))
        except LumaError as exc:
            output(str(exc))
        except (OSError, ValueError) as exc:
            output(f"REPL error: {exc}")
