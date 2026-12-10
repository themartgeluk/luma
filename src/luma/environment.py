from __future__ import annotations
from dataclasses import dataclass
from .errors import RuntimeLumaError

@dataclass(slots=True)
class Binding:
    value: object
    constant: bool = False

class Environment:
    def __init__(self,parent:'Environment|None'=None): self.values:dict[str,Binding]={}; self.parent=parent
    def define(self,name:str,value:object,constant:bool=False):
        if name in self.values: raise RuntimeLumaError(f"'{name}' is already defined in this scope")
        self.values[name]=Binding(value,constant)
    def binding(self,name:str):
        if name in self.values: return self.values[name]
        if self.parent: return self.parent.binding(name)
        raise RuntimeLumaError(f"Undefined variable '{name}'")
    def get(self,name:str): return self.binding(name).value
    def assign(self,name:str,value:object):
        b=self.binding(name)
        if b.constant: raise RuntimeLumaError(f"Cannot reassign constant '{name}'")
        b.value=value
