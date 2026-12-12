from __future__ import annotations
from dataclasses import dataclass, field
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
    declaration: object | None = None
    def call(self,args):
        if len(args)<self.minimum or (self.maximum is not None and len(args)>self.maximum):
            raise ValueError(f"{self.name} received an invalid number of arguments")
        return self.function(self.receiver,*args)


@dataclass(slots=True)
class LumaStructType:
    name: str
    fields: list[tuple[str, str]]
    methods: dict[str, object] = field(default_factory=dict)

    def construct(self, values):
        return LumaStructInstance(self.name, values, self.methods)


@dataclass(slots=True)
class LumaStructInstance:
    name: str
    fields: dict[str, Any]
    methods: dict[str, object] = field(default_factory=dict)

    def luma_property(self, name):
        if name not in self.fields:
            raise AttributeError(f"Struct {self.name} has no field '{name}'")
        return self.fields[name]

    def luma_set_property(self, name, value):
        if name not in self.fields:
            raise AttributeError(f"Struct {self.name} has no field '{name}'")
        self.fields[name] = value


@dataclass(frozen=True, slots=True)
class LumaEnumValue:
    enum_name: str
    variant: str

    def __str__(self):
        return f"{self.enum_name}.{self.variant}"


@dataclass(slots=True)
class LumaEnumType:
    name: str
    variants: tuple[str, ...]

    def luma_property(self, name):
        if name not in self.variants:
            raise AttributeError(f"Enum {self.name} has no variant '{name}'")
        return LumaEnumValue(self.name, name)
