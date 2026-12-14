# Functions

Functions are declared with the `function` keyword and closed with `end`.

## Declaration and call

```luma
function greet(name)
    return "Hello, {name}!"
end

say greet("World")
```

A function without an executed `return` produces `nil`. Functions may call other functions and may recurse.

## Parameters and defaults

Parameters are comma-separated. A parameter may have a type annotation and/or a default expression:

```luma
function welcome(name: Text, greeting: Text = "Hello") -> Text
    return "{greeting}, {name}"
end

say welcome("Ada")
say welcome("Grace", "Welcome")
```

Required parameters must appear before optional parameters. A required parameter after a defaulted parameter is a parse error. Defaults are evaluated when the call needs that argument.

## Return annotations

An optional arrow introduces the return type:

```luma
function add(a: Number, b: Number) -> Number
    return a + b
end
```

The static checker validates explicit return values against the annotation. It is a static contract, not a runtime conversion.

## Named arguments

User-defined functions accept named arguments:

```luma
function profile(name: Text, age: Number, active: Boolean = true)
    say "{name}: {age}, active={active}"
end

profile(name = "Ada", age = 36)
```

Positional arguments must come before named arguments. A parameter cannot be supplied more than once. Unknown names and missing required parameters are errors. Built-in and native functions currently accept positional arguments only. Struct methods accept positional and named arguments in the interpreter.

## Generic functions

Generic parameters follow the function name:

```luma
function identity<T>(value: T) -> T
    return value
end

function first<T>(items: List<T>) -> T
    return items[0]
end

say identity("LUMA")
say first([10, 20, 30])
```

The checker infers generic parameters from call arguments. Current inference supports direct type parameters and nested generic annotations such as `List<T>`. Explicit type arguments, generic bounds/constraints and generic structs are not implemented.

## Scope and closures

Functions use lexical environments. A function can refer to bindings from the environment in which it was declared. Nested functions and closures are represented by the interpreter runtime; function values and closures also exist in the ABI v2 native runtime design/implementation.

```luma
function make_counter()
    let count = 0
    function next()
        set count += 1
        return count
    end
    return next
end

let counter = make_counter()
say counter()
say counter()
```

The exact availability of closure behavior in standalone native compilation depends on the native VM subset; consult the compatibility page.

## Methods

A struct method is declared inside the struct and receives an implicit `self` binding. See [custom types](custom-types.md).

## Current limitations

There are no anonymous function/lambda declaration expressions in the current parser. Do not assume arrow functions, async functions, generators, variadic parameter syntax or keyword-only parameter syntax. Default parameters are not supported by the native compiler.
