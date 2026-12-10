# Modules

Every `.luma` file can be imported. Module paths are project-relative dotted paths: `helpers.text` resolves to `helpers/text.luma`. A module runs once per interpreter and its exported values are cached.

Only declarations prefixed with `export` are public. Module top-level code executes in an isolated module scope; unexported declarations remain private.

```luma
# math_tools.luma
export constant TAU = 6.28318
export function add(a, b)
    return a + b
end
```

```luma
# main.luma
import math_tools
say math_tools.add(10, 20)
say math_tools.TAU
```

An import's module object is read-only as a binding, though exported lists and objects remain mutable values. Circular imports are rejected with a chain diagnostic. Module files must remain inside the entry project's directory.
