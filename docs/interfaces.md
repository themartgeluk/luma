# Interfaces — explicit behavior contracts

**Status: implemented in the interpreter for method signatures and explicit conformance.** Interfaces are compile-time contracts; they do not create runtime inheritance or interface objects.

An interface declares required method names, parameter names/types and an optional return type:

```luma
interface Drawable
    function draw()
    end
end

interface Named
    function label() -> Text
    end
end
```

A struct opts into one or more interfaces with `implements`:

```luma
struct Widget implements Drawable, Named
    name: Text

    function draw()
        say self.name
    end

    function label() -> Text
        return self.name
    end
end

let widget = Widget(name = "LUMA")
widget.draw()
say widget.label()
```

The checker verifies every required method exists and that parameter count, names, declared types and return type match the interface contract. Multiple interfaces are supported. A struct method uses the implicit `self` receiver and executes through normal interpreter method dispatch.

## Current boundaries

- Conformance is explicit; LUMA does not infer interfaces structurally.
- Interface methods currently describe signatures only and cannot contain bodies.
- Signature matching is exact; there are no variance rules, default interface methods, associated types or generic interfaces.
- Interface declarations are erased during native lowering, but structs (including their methods) are still rejected by the native compiler.
- Interfaces do not provide runtime casts, inheritance or dynamic interface dispatch.
