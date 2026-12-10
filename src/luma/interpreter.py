import re
import time
from .ast_nodes import *
from .environment import Environment
from .runtime import LumaFunction
from .errors import RuntimeLumaError

class _ReturnSignal(Exception):
    def __init__(self, value): self.value = value

class Interpreter:
    def __init__(self, output=print):
        self.output = output
        self.globals = Environment()
        self.env = self.globals
        self.globals.define("clock", lambda: time.time())

    def run(self, program):
        self.execute_block(program.statements, self.env)

    def execute_block(self, statements, env):
        previous = self.env
        self.env = env
        try:
            for stmt in statements: self.execute(stmt)
        finally:
            self.env = previous

    def execute(self, node):
        if isinstance(node, Let): self.env.define(node.name, self.evaluate(node.value))
        elif isinstance(node, Assign): self.env.assign(node.name, self.evaluate(node.value))
        elif isinstance(node, Say): self.output(self.evaluate(node.value))
        elif isinstance(node, If):
            self.execute_block(node.yes if self.evaluate(node.condition) else node.no, Environment(self.env))
        elif isinstance(node, Function): self.env.define(node.name, LumaFunction(node, self.env))
        elif isinstance(node, Return): raise _ReturnSignal(None if node.value is None else self.evaluate(node.value))
        elif isinstance(node, Repeat):
            count = self.evaluate(node.count)
            if not isinstance(count, int) or count < 0 or count > 1_000_000:
                raise RuntimeLumaError("repeat count must be an integer from 0 to 1,000,000")
            for _ in range(count): self.execute_block(node.body, Environment(self.env))
        else: raise RuntimeLumaError(f"Unknown statement: {type(node).__name__}")

    def evaluate(self, node):
        if isinstance(node, Literal): return node.value
        if isinstance(node, Variable): return self.env.get(node.name)
        if isinstance(node, Interpolated):
            return re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)\}", lambda m: str(self.env.get(m.group(1))), node.value)
        if isinstance(node, Unary):
            value = self.evaluate(node.right)
            if node.op == "MINUS": return -value
            return not value
        if isinstance(node, Binary):
            a, b = self.evaluate(node.left), self.evaluate(node.right)
            ops = {"PLUS":lambda:a+b, "MINUS":lambda:a-b, "STAR":lambda:a*b,
                   "SLASH":lambda:a/b, "PERCENT":lambda:a%b, "EQ":lambda:a==b,
                   "NE":lambda:a!=b, "LT":lambda:a<b, "LE":lambda:a<=b,
                   "GT":lambda:a>b, "GE":lambda:a>=b, "AND":lambda:bool(a and b),
                   "OR":lambda:bool(a or b)}
            try: return ops[node.op]()
            except ZeroDivisionError: raise RuntimeLumaError("Division by zero")
        if isinstance(node, Call):
            fn = self.evaluate(node.callee)
            args = [self.evaluate(arg) for arg in node.args]
            if isinstance(fn, LumaFunction):
                if len(args) != len(fn.declaration.params): raise RuntimeLumaError("Incorrect number of arguments")
                local = Environment(fn.closure)
                for name, value in zip(fn.declaration.params, args): local.define(name, value)
                try: self.execute_block(fn.declaration.body, local)
                except _ReturnSignal as signal: return signal.value
                return None
            if callable(fn): return fn(*args)
            raise RuntimeLumaError("Only functions can be called")
        raise RuntimeLumaError(f"Unknown expression: {type(node).__name__}")
