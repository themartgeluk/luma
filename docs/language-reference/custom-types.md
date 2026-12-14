# Structs, enums and interfaces

These declarations are supported by the interpreter and static checker. They are not currently supported by the native compiler.

## Struct declarations

A struct declares typed fields and optionally methods:

```luma
struct User
    name: Text
    age: Number
    active: Boolean
end
```

A struct must contain at least one field or method. Field declarations are written one per line as `name: Type`.

## Constructing instances

Pass values by field name or in declaration order:

```luma
let first = User(name = "Ada", age = 36, active = true)
let second = User("Grace", 40, true)
say first.name
```

The checker validates known constructor field names, missing values, duplicate values and field types. A struct instance stores its declared fields. Unknown fields and invalid construction produce diagnostics/errors.

## Field mutation

```luma
set first.age = 37
```

Known fields can be updated. The static checker checks assignment compatibility for known fields.

## Methods and self

Methods are declared inside the struct. The interpreter binds an implicit `self` to the current instance:

```luma
struct Counter
    value: Number

    function increment(amount: Number = 1) -> Number
        set self.value += amount
        return self.value
    end
end

let counter = Counter(value = 0)
say counter.increment()
say counter.increment(4)
```

Methods support positional and named arguments, defaults and type annotations. There are no visibility modifiers, inheritance or custom constructor bodies.

## Enums

The supported enum form contains named, payload-free variants:

```luma
enum Status
    waiting
    running
    complete
end

let state = Status.running
say state == Status.running
```

Variants are accessed through the enum type name. Duplicate variant names are rejected. Enum equality compares enum type and variant. Payload/data-carrying variants are not supported.

## Interfaces

An interface declares one or more function signatures and no method bodies:

```luma
interface Describable
    function describe() -> Text
end
```

A struct may declare that it implements one or more interfaces:

```luma
struct Book implements Describable
    title: Text

    function describe() -> Text
        return self.title
    end
end
```

The checker validates the required method names and signatures against the struct. Interfaces are compile-time contracts: there are no runtime interface objects, inheritance or dynamic interface dispatch.

## Type aliases

A type alias is a compile-time declaration and can name an existing type or union:

```luma
type Identifier = Number | Text
```

Aliases are erased during native lowering. Recursive aliases are rejected; generic aliases are not supported.
