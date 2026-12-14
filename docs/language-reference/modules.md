# Modules and imports

The language supports module imports and exported declarations through the interpreter's module loader.

## Import a module

```luma
import math_tools
say math_tools.square(9)
```

The default local binding is the final segment of the dotted module name. An alias can override it:

```luma
import helpers.text as text_tools
```

Standard-library modules use the `std.` prefix:

```luma
import std.math
say std.math.sqrt(81)
```

## Import selected names

```luma
from math_tools import square, cube
from helpers.text import title_case as title
```

Each imported name may be renamed with `as`. Missing exports produce a runtime import error.

## Export declarations

Use `export` before a supported declaration:

```luma
export function square(value: Number) -> Number
    return value * value
end

export constant DEFAULT_SIZE = 10
export let greeting = "Hello"
```

The parser accepts export before functions, constants, let declarations, structs and enums. Interfaces and type aliases are compile-time declarations and are not part of the export wrapper's supported declaration list.

## Module resolution

The interpreter resolves modules through its module loader relative to the project root and the module naming conventions used by the project. Project roots are discovered by walking upward from the source directory to a directory containing `luma.toml`; when no manifest is found, the source directory is used as the root.

The standard library is provided by the interpreter without a separate package installation.

## Native compiler boundary

Native module imports are not currently supported by the standalone native compiler. The compiler rejects imports instead of implying that the Python interpreter's module loader is embedded in the native executable.
