from __future__ import annotations

class LumaError(Exception):
    category = "LUMA error"
    code = "LUMA0001"
    def __init__(self, message: str, *, filename: str = "<source>", line: int = 1,
                 column: int = 1, source: str = "", suggestion: str | None = None):
        super().__init__(message)
        self.message, self.filename, self.line, self.column, self.source = message, filename, line, column, source
        self.suggestion = suggestion
    def __str__(self) -> str:
        head = f"{self.category} [{self.code}]: {self.message} ({self.filename}:{self.line}:{self.column})"
        lines = self.source.splitlines()
        if 1 <= self.line <= len(lines):
            text = lines[self.line - 1]
            head = f"{head}\n  {text}\n  {' ' * max(0, self.column - 1)}^"
        if self.suggestion:
            head += f"\n  suggestion: {self.suggestion}"
        return head

class LexError(LumaError):
    category = "Lexical error"
    code = "LUMA1001"

class ParseError(LumaError):
    category = "Syntax error"
    code = "LUMA2001"

class TypeCheckError(LumaError):
    category = "Type error"
    code = "LUMA4001"

class RuntimeLumaError(LumaError):
    category = "Runtime error"
    code = "LUMA3001"
