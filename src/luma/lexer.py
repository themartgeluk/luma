from .tokens import Token, KEYWORDS
from .errors import LexError

class Lexer:
    def __init__(self, source):
        self.source = source
        self.i = 0
        self.line = 1
        self.col = 1
        self.tokens = []

    def advance(self):
        ch = self.source[self.i]
        self.i += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def add(self, kind, value, line, col):
        self.tokens.append(Token(kind, value, line, col))

    def scan(self):
        while self.i < len(self.source):
            ch = self.source[self.i]
            if ch in " \t\r":
                self.advance()
            elif ch == "\n":
                line, col = self.line, self.col
                self.advance()
                self.add("NEWLINE", "\n", line, col)
            elif ch == "#":
                while self.i < len(self.source) and self.source[self.i] != "\n":
                    self.advance()
            elif ch.isdigit():
                self.number()
            elif ch.isalpha() or ch == "_":
                self.word()
            elif ch in "\"'":
                self.string()
            else:
                self.symbol()
        self.add("EOF", None, self.line, self.col)
        return self.tokens

    def number(self):
        line, col, start = self.line, self.col, self.i
        while self.i < len(self.source) and self.source[self.i].isdigit():
            self.advance()
        if self.i < len(self.source) and self.source[self.i] == "." and self.i + 1 < len(self.source) and self.source[self.i+1].isdigit():
            self.advance()
            while self.i < len(self.source) and self.source[self.i].isdigit():
                self.advance()
        raw = self.source[start:self.i]
        self.add("NUMBER", float(raw) if "." in raw else int(raw), line, col)

    def word(self):
        line, col, start = self.line, self.col, self.i
        while self.i < len(self.source) and (self.source[self.i].isalnum() or self.source[self.i] == "_"):
            self.advance()
        word = self.source[start:self.i]
        kind = KEYWORDS.get(word, "IDENT")
        value = True if kind == "TRUE" else False if kind == "FALSE" else None if kind == "NIL" else word
        self.add(kind, value, line, col)

    def string(self):
        line, col = self.line, self.col
        quote = self.advance()
        chars = []
        while self.i < len(self.source) and self.source[self.i] != quote:
            ch = self.advance()
            if ch == "\\":
                if self.i >= len(self.source):
                    raise LexError(f"Unfinished escape at {self.line}:{self.col}")
                esc = self.advance()
                chars.append({"n":"\n", "t":"\t", "r":"\r"}.get(esc, esc))
            else:
                chars.append(ch)
        if self.i >= len(self.source):
            raise LexError(f"Unterminated string at {line}:{col}")
        self.advance()
        self.add("STRING", "".join(chars), line, col)

    def symbol(self):
        line, col = self.line, self.col
        ch = self.advance()
        pairs = {"==":"EQ", "!=":"NE", "<=":"LE", ">=":"GE"}
        if self.i < len(self.source) and ch + self.source[self.i] in pairs:
            pair = ch + self.advance()
            self.add(pairs[pair], pair, line, col)
            return
        kinds = {"+":"PLUS", "-":"MINUS", "*":"STAR", "/":"SLASH",
                 "%":"PERCENT", "(":"LPAREN", ")":"RPAREN", ",":"COMMA",
                 "=":"EQUAL", "<":"LT", ">":"GT"}
        if ch not in kinds:
            raise LexError(f"Unexpected character {ch!r} at {line}:{col}")
        self.add(kinds[ch], ch, line, col)

def lex(source):
    return Lexer(source).scan()
