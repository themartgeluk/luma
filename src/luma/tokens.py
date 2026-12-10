from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    value: Any
    line: int
    column: int
    offset: int = 0

KEYWORDS = {
    "let":"LET", "set":"SET", "constant":"CONSTANT", "say":"SAY",
    "if":"IF", "otherwise":"OTHERWISE", "end":"END", "function":"FUNCTION",
    "return":"RETURN", "repeat":"REPEAT", "times":"TIMES", "while":"WHILE",
    "break":"BREAK", "continue":"CONTINUE", "true":"TRUE", "false":"FALSE",
    "nil":"NIL", "null":"NIL", "and":"AND", "or":"OR", "not":"NOT",
    "import":"IMPORT", "from":"FROM", "as":"AS", "export":"EXPORT",
    "type":"TYPE", "struct":"STRUCT", "enum":"ENUM", "interface":"INTERFACE",
    "implements":"IMPLEMENTS", "match":"MATCH", "case":"CASE", "try":"TRY",
    "catch":"CATCH", "finally":"FINALLY", "throw":"THROW", "async":"ASYNC",
    "await":"AWAIT"
}
