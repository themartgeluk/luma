from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(slots=True)
class Node:
    line: int = 1
    column: int = 1
@dataclass(slots=True)
class Program(Node):
    statements: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class Let(Node):
    name: str = ""
    value: Node | None = None
    annotation: str | None = None
@dataclass(slots=True)
class Constant(Node):
    name: str = ""
    value: Node | None = None
    annotation: str | None = None
@dataclass(slots=True)
class Assign(Node):
    target: Node | None = None
    op: str = "EQUAL"
    value: Node | None = None
@dataclass(slots=True)
class Say(Node):
    value: Node | None = None
@dataclass(slots=True)
class If(Node):
    branches: list[tuple[Node, list[Node]]] = field(default_factory=list)
    otherwise: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class Function(Node):
    name: str = ""
    params: list[tuple[str, Node | None]] = field(default_factory=list)
    body: list[Node] = field(default_factory=list)
    param_types: list[str | None] = field(default_factory=list)
    return_type: str | None = None
    generic_params: list[str] = field(default_factory=list)
@dataclass(slots=True)
class Return(Node):
    value: Node | None = None
@dataclass(slots=True)
class Repeat(Node):
    count: Node | None = None
    body: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class While(Node):
    condition: Node | None = None
    body: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class Break(Node): pass
@dataclass(slots=True)
class Continue(Node): pass
@dataclass(slots=True)
class ExprStmt(Node):
    expression: Node | None = None
@dataclass(slots=True)
class Literal(Node):
    value: Any = None
@dataclass(slots=True)
class Variable(Node):
    name: str = ""
@dataclass(slots=True)
class Unary(Node):
    op: str = ""
    right: Node | None = None
@dataclass(slots=True)
class Binary(Node):
    left: Node | None = None
    op: str = ""
    right: Node | None = None
@dataclass(slots=True)
class Call(Node):
    callee: Node | None = None
    args: list[Node] = field(default_factory=list)
    named_args: list[tuple[str, Node]] = field(default_factory=list)
@dataclass(slots=True)
class Interpolated(Node):
    value: str = ""
@dataclass(slots=True)
class ListLiteral(Node):
    items: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class ObjectLiteral(Node):
    entries: list[tuple[str, Node]] = field(default_factory=list)
@dataclass(slots=True)
class Get(Node):
    obj: Node | None = None
    name: str = ""
@dataclass(slots=True)
class Index(Node):
    obj: Node | None = None
    index: Node | None = None
@dataclass(slots=True)
class Export(Node):
    statement: Node | None = None
@dataclass(slots=True)
class Import(Node):
    module: str = ""
    alias: str = ""
@dataclass(slots=True)
class FromImport(Node):
    module: str = ""
    names: list[tuple[str, str]] = field(default_factory=list)
@dataclass(slots=True)
class TypeAlias(Node):
    name: str = ""
    target: str = ""
    generic_params: list[str] = field(default_factory=list)
@dataclass(slots=True)
class Struct(Node):
    name: str = ""
    fields: list[tuple[str, str]] = field(default_factory=list)
    methods: list[Function] = field(default_factory=list)
    interfaces: list[str] = field(default_factory=list)
    generic_params: list[str] = field(default_factory=list)
@dataclass(slots=True)
class Enum(Node):
    name: str = ""
    variants: list[str] = field(default_factory=list)
@dataclass(slots=True)
class Interface(Node):
    name: str = ""
    methods: list[tuple[str, list[tuple[str, str | None]], str | None]] = field(default_factory=list)
@dataclass(slots=True)
class MatchCase(Node):
    pattern: Node | None = None
    body: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class Match(Node):
    value: Node | None = None
    cases: list[MatchCase] = field(default_factory=list)
    otherwise: list[Node] = field(default_factory=list)
@dataclass(slots=True)
class TryCatch(Node):
    body: list[Node] = field(default_factory=list)
    error_name: str = "error"
    catcher: list[Node] = field(default_factory=list)
    finalizer: list[Node] = field(default_factory=list)
    has_catch: bool = False
@dataclass(slots=True)
class Throw(Node):
    value: Node | None = None
