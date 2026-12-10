from dataclasses import dataclass

@dataclass(frozen=True)
class Token:
    kind: str
    value: object
    line: int
    column: int

KEYWORDS = {
    "let": "LET", "say": "SAY", "if": "IF", "otherwise": "OTHERWISE",
    "end": "END", "function": "FUNCTION", "return": "RETURN",
    "repeat": "REPEAT", "times": "TIMES", "true": "TRUE",
    "false": "FALSE", "nil": "NIL", "and": "AND", "or": "OR",
    "not": "NOT",
}
