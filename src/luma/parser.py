from .errors import ParseError
from .ast_nodes import *

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0

    def peek(self): return self.tokens[self.i]
    def at(self, *kinds): return self.peek().kind in kinds
    def take(self): t = self.peek(); self.i += 1; return t
    def match(self, *kinds):
        if self.at(*kinds): return self.take()
        return None
    def expect(self, kind):
        t = self.match(kind)
        if not t: raise ParseError(f"Expected {kind} at {self.peek().line}:{self.peek().column}")
        return t
    def separators(self):
        while self.match("NEWLINE"): pass

    def parse(self):
        statements = []
        self.separators()
        while not self.at("EOF"):
            statements.append(self.statement())
            self.separators()
        return Program(statements)

    def block(self, stops):
        body = []
        self.separators()
        while not self.at(*stops, "EOF"):
            body.append(self.statement())
            self.separators()
        return body

    def statement(self):
        if self.match("LET"):
            name = self.expect("IDENT").value
            self.expect("EQUAL")
            return Let(name, self.expression())
        if self.match("SAY"): return Say(self.expression())
        if self.match("IF"):
            cond = self.expression()
            yes = self.block(("OTHERWISE", "END"))
            no = []
            if self.match("OTHERWISE"): no = self.block(("END",))
            self.expect("END")
            return If(cond, yes, no)
        if self.match("FUNCTION"):
            name = self.expect("IDENT").value
            self.expect("LPAREN")
            params = []
            if not self.at("RPAREN"):
                params.append(self.expect("IDENT").value)
                while self.match("COMMA"): params.append(self.expect("IDENT").value)
            self.expect("RPAREN")
            body = self.block(("END",))
            self.expect("END")
            return Function(name, params, body)
        if self.match("RETURN"):
            return Return(None if self.at("NEWLINE", "END", "EOF") else self.expression())
        if self.match("REPEAT"):
            count = self.expression()
            self.expect("TIMES")
            body = self.block(("END",))
            self.expect("END")
            return Repeat(count, body)
        if self.at("IDENT") and self.tokens[self.i+1].kind == "EQUAL":
            name = self.take().value
            self.take()
            return Assign(name, self.expression())
        raise ParseError(f"Unexpected token {self.peek().kind} at {self.peek().line}:{self.peek().column}")

    def expression(self, min_prec=0):
        left = self.prefix()
        precedence = {"OR":1, "AND":2, "EQ":3, "NE":3, "LT":3, "LE":3, "GT":3, "GE":3,
                      "PLUS":4, "MINUS":4, "STAR":5, "SLASH":5, "PERCENT":5}
        while self.peek().kind in precedence and precedence[self.peek().kind] >= min_prec:
            op = self.take().kind
            prec = precedence[op]
            right = self.expression(prec + 1)
            left = Binary(left, op, right)
        return left

    def prefix(self):
        if self.match("MINUS"): return Unary("MINUS", self.expression(6))
        if self.match("NOT"): return Unary("NOT", self.expression(6))
        if self.match("NUMBER"): return Literal(self.tokens[self.i-1].value)
        if self.match("STRING"):
            value = self.tokens[self.i-1].value
            return Interpolated(value) if "{" in value and "}" in value else Literal(value)
        if self.match("TRUE"): return Literal(True)
        if self.match("FALSE"): return Literal(False)
        if self.match("NIL"): return Literal(None)
        if self.match("IDENT"):
            expr = Variable(self.tokens[self.i-1].value)
            while self.match("LPAREN"):
                args = []
                if not self.at("RPAREN"):
                    args.append(self.expression())
                    while self.match("COMMA"): args.append(self.expression())
                self.expect("RPAREN")
                expr = Call(expr, args)
            return expr
        if self.match("LPAREN"):
            expr = self.expression()
            self.expect("RPAREN")
            return expr
        raise ParseError(f"Expected expression at {self.peek().line}:{self.peek().column}")

def parse(tokens):
    return Parser(tokens).parse()
