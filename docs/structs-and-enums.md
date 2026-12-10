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

- No methods, constructors with custom logic, visibility modifiers or inheritance.
- No associated data/payload variants.
- No generic structs.
- No destructuring or serialization contract.
- Struct/enum declarations are rejected by the native compiler with an explicit diagnostic.
- Interfaces and trait implementations are not available yet.
