from __future__ import annotations
from pathlib import Path
from .lexer import lex
from .parser import parse
from .stdlib import build_std
class ModuleLoader:
    def __init__(self,root,output,input_fn):
        self.root=Path(root).resolve();self.output=output;self.input_fn=input_fn;self.cache={};self.loading=[];self.std_modules=None;self.std_namespace=None
    def _stdlib(self,requester):
        if self.std_modules is None:
            self.std_modules=build_std(requester,self.root)
            self.std_namespace={name[4:]:module for name,module in self.std_modules.items()}
        return self.std_namespace
    def import_module(self,name,node,requester):
        if name=="std":return self._stdlib(requester)
        if name.startswith("std."):
            self._stdlib(requester)
            if name not in self.std_modules:requester.error(f"Unknown standard-library module '{name}'",node)
            return self.std_modules[name]
        parts=name.split(".")
        if any(not p.isidentifier() for p in parts):requester.error(f"Invalid module name '{name}'",node)
        candidate=self.root.joinpath(*parts).with_suffix(".luma").resolve()
        try:candidate.relative_to(self.root)
        except ValueError:requester.error("Module path escapes the project directory",node)
        if candidate in self.loading:requester.error("Circular import detected: "+" -> ".join(str(p.relative_to(self.root)) for p in self.loading+[candidate]),node)
        if candidate in self.cache:return self.cache[candidate]
        if not candidate.is_file():requester.error(f"Module '{name}' not found (looked for {candidate.relative_to(self.root)})",node)
        self.loading.append(candidate)
        try:
            source=candidate.read_text(encoding="utf-8")
            program=parse(lex(source,str(candidate)),source,str(candidate))
            from .interpreter import Interpreter
            child=Interpreter(self.output,self.input_fn,source=source,filename=str(candidate),module_loader=self)
            child.run(program)
            if not child.exports:requester.error(f"Module '{name}' exports nothing; use 'export' declarations",node)
            self.cache[candidate]=child.exports
            return child.exports
        except OSError as exc:requester.error(f"Cannot load module '{name}': {exc}",node)
        finally:self.loading.pop()
