from __future__ import annotations

class LumaError(Exception):
    category = "LUMA error"
    def __init__(self, message: str, *, filename: str = "<source>", line: int = 1, column: int = 1, source: str = ""):
        super().__init__(message)
        self.message, self.filename, self.line, self.column, self.source = message, filename, line, column, source
    def __str__(self) -> str:
        head = f"{self.category}: {self.message} ({self.filename}:{self.line}:{self.column})"
        lines = self.source.splitlines()
        if 1 <= self.line <= len(lines):
            text = lines[self.line - 1]
            return f"{head}\n  {text}\n  {' ' * max(0, self.column - 1)}^"
        return head

class LexError(LumaError): category = "Lexical error"
class ParseError(LumaError): category = "Syntax error"
class TypeCheckError(LumaError): category = "Type error"
class RuntimeLumaError(LumaError): category = "Runtime error"
