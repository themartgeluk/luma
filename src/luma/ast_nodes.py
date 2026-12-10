from dataclasses import dataclass

@dataclass
class Program: statements: list
@dataclass
class Let: name: str; value: object
@dataclass
class Assign: name: str; value: object
@dataclass
class Say: value: object
@dataclass
class If: condition: object; yes: list; no: list
@dataclass
class Function: name: str; params: list; body: list
@dataclass
class Return: value: object
@dataclass
class Repeat: count: object; body: list
@dataclass
class Literal: value: object
@dataclass
class Variable: name: str
@dataclass
class Unary: op: str; right: object
@dataclass
class Binary: left: object; op: str; right: object
@dataclass
class Call: callee: object; args: list
@dataclass
class Interpolated: value: str
