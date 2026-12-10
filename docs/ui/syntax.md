# LUMA UI syntax

The first UI release deliberately uses ordinary LUMA expressions and functions rather than adding a second parser grammar. Component constructors return UI descriptors; show(window(...)) launches the application.

```luma
let value = state("Hello")
function update_value()
    value.update("Updated from LUMA")
end
let main = window({title: "Example", width: 800, height: 500},
    column([
        heading("Welcome", {size: 30}),
        label(value),
        button("Update", update_value)
    ], {padding: 16, gap: 8}))
show(main)
```

Component constructors accept an optional final object for properties. Lists of components are passed to layout constructors. Event handlers are named LUMA functions; optional button arguments are supplied as a list after the callback. State values are read through .value and changed through .update(value).
