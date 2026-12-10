class LumaError(Exception):
    """Base class for language errors."""

class LexError(LumaError):
    pass

class ParseError(LumaError):
    pass

class RuntimeLumaError(LumaError):
    pass
