from __future__ import annotations
from .tokens import Token, KEYWORDS
from .errors import LexError

class Lexer:
    def __init__(self, source: str, filename: str = "<source>"):
        self.source, self.filename = source, filename
        self.i = 0; self.line = 1; self.col = 1; self.tokens: list[Token] = []
    def advance(self) -> str:
        ch = self.source[self.i]; self.i += 1
        if ch == "\n": self.line += 1; self.col = 1
        else: self.col += 1
        return ch
    def add(self, kind, value, line, col, offset): self.tokens.append(Token(kind, value, line, col, offset))
    def error(self, msg, line=None, col=None):
        raise LexError(msg, filename=self.filename, line=line or self.line, column=col or self.col, source=self.source)
    def scan(self) -> list[Token]:
        while self.i < len(self.source):
            ch = self.source[self.i]
            if ch in " \t\r": self.advance()
            elif ch == "\n":
                l,c,o=self.line,self.col,self.i; self.advance(); self.add("NEWLINE","\n",l,c,o)
            elif ch == "#" or self.source.startswith("///", self.i):
                while self.i < len(self.source) and self.source[self.i] != "\n": self.advance()
            elif ch.isdigit(): self.number()
            elif ch.isalpha() or ch == "_": self.word()
            elif ch in "\"'": self.string()
            else: self.symbol()
        self.add("EOF",None,self.line,self.col,self.i)
        return self.tokens
    def number(self):
        l,c,o=self.line,self.col,self.i
        while self.i<len(self.source) and self.source[self.i].isdigit(): self.advance()
        if self.i<len(self.source) and self.source[self.i]=="." and self.i+1<len(self.source) and self.source[self.i+1].isdigit():
            self.advance()
            while self.i<len(self.source) and self.source[self.i].isdigit(): self.advance()
        raw=self.source[o:self.i]; self.add("NUMBER",float(raw) if "." in raw else int(raw),l,c,o)
    def word(self):
        l,c,o=self.line,self.col,self.i
        while self.i<len(self.source) and (self.source[self.i].isalnum() or self.source[self.i]=="_"): self.advance()
        w=self.source[o:self.i]; k=KEYWORDS.get(w,"IDENT")
        v=True if k=="TRUE" else False if k=="FALSE" else None if k=="NIL" else w
        self.add(k,v,l,c,o)
    def string(self):
        l,c,o=self.line,self.col,self.i; quote=self.source[self.i]
        triple=self.source.startswith(quote*3,self.i)
        delim=quote*3 if triple else quote
        for _ in delim: self.advance()
        chars=[]
        while self.i<len(self.source) and not self.source.startswith(delim,self.i):
            ch=self.advance()
            if ch=="\\":
                if self.i>=len(self.source): self.error("Unfinished escape sequence",l,c)
                esc=self.advance(); mapping={"n":"\n","t":"\t","r":"\r","0":"\0"}
                if esc=="\n": continue
                chars.append(mapping.get(esc,esc))
            elif ch=="\n" and not triple: self.error("A newline in a quoted string must use triple quotes",l,c)
            else: chars.append(ch)
        if self.i>=len(self.source): self.error("Unterminated string literal",l,c)
        for _ in delim: self.advance()
        self.add("STRING","".join(chars),l,c,o)
    def symbol(self):
        l,c,o=self.line,self.col,self.i
        for sym,k in (("**=","POWER_EQUAL"),("->","ARROW"),("+=","PLUS_EQUAL"),("-=","MINUS_EQUAL"),("*=","STAR_EQUAL"),("/=","SLASH_EQUAL"),("**","POWER"),("==","EQ"),("!=","NE"),(">=","GE"),("<=","LE")):
            if self.source.startswith(sym,self.i):
                for _ in sym: self.advance()
                self.add(k,sym,l,c,o); return
        ch=self.advance(); kinds={"+":"PLUS","-":"MINUS","*":"STAR","/":"SLASH","%":"PERCENT","=":"EQUAL",">":"GT","<":"LT","(":"LPAREN",")":"RPAREN","[":"LBRACKET","]":"RBRACKET","{":"LBRACE","}":"RBRACE",",":"COMMA",":":"COLON",".":"DOT","|":"PIPE","?":"QUESTION"}
        if ch not in kinds: self.error(f"Unexpected character {ch!r}",l,c)
        self.add(kinds[ch],ch,l,c,o)

def lex(source: str, filename: str = "<source>") -> list[Token]: return Lexer(source,filename).scan()
