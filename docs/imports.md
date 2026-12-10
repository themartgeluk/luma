# Imports

`import name` loads a project module and binds its final path segment. `import helpers.text as text_tools` binds an alias. `from name import function, VALUE` imports selected exports directly; selective imports can also use aliases.

```luma
import helpers.text as text_tools
from math_tools import add as sum_values
say text_tools.title_case("hello")
say sum_values(3, 4)
```

Use `import std.math` to bind the `std` namespace, then access `std.math.sqrt(81)`. Use `from std.math import sqrt` for direct imports.

Names already defined in the current scope cannot be overwritten by imports. Missing modules, missing exports, malformed module names and circular imports are errors at the import statement's source location.
