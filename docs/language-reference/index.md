# LUMA language reference

This section is the reference manual for the language implemented by the current LUMA source tree. It describes syntax and semantics rather than only giving a quick tour.

LUMA is a newline-separated, block-structured language. Its current front end consists of a lexer, parser, AST, conservative static type checker and tree-walking interpreter. The native compiler uses a deliberately smaller supported subset. A feature being accepted by the interpreter does **not** automatically mean it can be compiled to a standalone native executable.

## Reference map

- [Lexical structure](lexical-structure.md): source files, names, comments, whitespace, strings and literal values.
- [Expressions and operators](expressions.md): precedence, arithmetic, comparisons, boolean operations, calls, properties and indexes.
- [Declarations and types](declarations-and-types.md): variables, constants, annotations, aliases, unions, optionals and generic functions.
- [Statements and control flow](statements.md): output, assignment, conditions, loops, return and loop control.
- [Functions](functions.md): parameters, defaults, named arguments, closures and return values.
- [Collections and objects](collections.md): lists, object literals, indexing, mutation and built-in operations.
- [Structs, enums and interfaces](custom-types.md): custom data types and the supported interpreter behavior.
- [Modules and imports](modules.md): import forms, exports, standard modules and native restrictions.
- [Errors and exceptions](errors.md): diagnostics, try/catch/finally and throw.
- [Built-in functions](builtins.md): global functions and exact argument forms.
- [Feature compatibility](compatibility.md): interpreter, static checker and native compiler boundaries.

## A complete small program

```luma
# A small LUMA program
constant TAX_RATE: Number = 0.21

function total(price: Number, quantity: Number = 1) -> Number
    return price * quantity * (1 + TAX_RATE)
end

let products = ["book", "pen", "notebook"]
let subtotal = total(12.50, quantity = 2)

if subtotal > 20
    say "Order total: {subtotal}"
otherwise
    say "Small order: {subtotal}"
end

repeat length(products) times
    say products[0]
    break
end
```

The example uses syntax documented on the linked pages. It is not intended to imply that every interpreter feature is supported by the native backend.

## Conventions used in this manual

- **Implemented** means the current repository contains an implementation and tests or runtime paths for the feature.
- **Interpreter** means the feature is supported by the Python-hosted LUMA interpreter.
- **Static** means the type checker validates a contract before execution; it does not mean values are dynamically wrapped in runtime type objects.
- **Native limitation** means the native compiler/VM rejects the feature or supports only a smaller subset.
- Examples use four spaces for indentation. Indentation is for readability; block boundaries are determined by keywords such as `end`.
