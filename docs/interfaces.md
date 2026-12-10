# Interfaces and traits — design note

**Status: not implemented.** This document records the intended direction; it is not executable LUMA syntax yet.

LUMA interfaces should describe required behavior without dictating an inheritance hierarchy. The first implementation should favor explicit conformance declarations and compile-time validation.

Proposed direction:

    interface Drawable
        function draw()
    end

    struct Circle
        radius: Number
    end

    # Future syntax — not accepted by the current parser:
    implement Drawable for Circle
        function draw()
            say "Drawing circle"
        end
    end

Design constraints before implementation:
- A conformance must provide every required method.
- Method signatures, parameter names/defaults and return contracts must be checked.
- A type may implement multiple interfaces.
- Interface compatibility must be explicit and deterministic.
- Runtime dispatch must work identically in the interpreter and any supported native backend.
- Diagnostics must identify the missing or incompatible method.

Struct method declarations and interpreter method dispatch are now available, but the current language still has no interface declarations, implement syntax or trait compatibility checks.
