from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Any

@dataclass(slots=True)
class LumaFunction:
    declaration: object
    closure: object

@dataclass(slots=True)
class NativeFunction:
    name: str
    function: Callable[..., Any]
    minimum: int
    maximum: int|None = None
    def call(self,args):
        if len(args)<self.minimum or (self.maximum is not None and len(args)>self.maximum):
            expected=str(self.minimum) if self.minimum==self.maximum else f"{self.minimum}..{self.maximum or 'many'}"
            raise ValueError(f"{self.name} expects {expected} argument(s), got {len(args)}")
        return self.function(*args)

@dataclass(slots=True)
class BoundMethod:
    name: str
    receiver: object
    function: Callable[..., Any]
    minimum: int=0
    maximum: int|None=0
    def call(self,args):
        if len(args)<self.minimum or (self.maximum is not None and len(args)>self.maximum):
            raise ValueError(f"{self.name} received an invalid number of arguments")
        return self.function(self.receiver,*args)
