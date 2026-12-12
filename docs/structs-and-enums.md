# Structs and enums

**Status: implemented in the Phase 14 interpreter subset; native compilation is not yet supported.**

## Struct declarations

A struct declares a named collection of typed fields. Each field is written on its own line and the declaration ends with end.

    struct User
        name: Text
        age: Number
        active: Boolean
    end

Construct values by field name or in declaration order:

    let first = User(name = "Mart", age = 16, active = true)
    let second = User("Ada", 32, true)
    say first.name
    set first.age = 17

The checker validates constructor field names, missing values, duplicate values and field types. It also checks assignments to known struct fields. Unknown dynamic properties remain outside the static guarantees.

## Enum declarations

The current enum subset has payload-free variants:

    enum Status
        waiting
        running
        completed
        failed
    end

    let current = Status.running
    say current == Status.running

Qualified enum values compare by enum name and variant. Unknown variants are rejected during type checking.

## Current limitations

- No custom constructor bodies, visibility modifiers or inheritance. Struct methods with implicit `self`, typed parameters, defaults and return annotations are supported by the interpreter.
- No associated data/payload variants.
- No generic structs.
- No destructuring or serialization contract.
- Struct/enum declarations are rejected by the native compiler with an explicit diagnostic.
- Explicit interfaces and struct conformance checks are supported by the interpreter; there is no runtime interface object or dynamic dispatch.


## Struct methods

Structs may declare methods alongside fields. Methods receive an implicit, read-only binding named `self` that refers to the current instance. Methods can read and update fields, use typed parameters, defaults and return annotations, and are called with ordinary property-call syntax.

```luma
struct Counter
    value: Number

    function add(amount: Number = 1) -> Number
        set self.value += amount
        return self.value
    end
end

let counter = Counter(value = 2)
say counter.add()
say counter.add(3)
```

The interpreter supports method dispatch, positional and named arguments, typed parameters, defaults and return annotations. Visibility modifiers are not implemented yet. The native compiler rejects structs (including their methods) explicitly.
