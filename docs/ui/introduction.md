# LUMA UI

LUMA UI is the desktop application framework introduced in LUMA 0.8. It lets ordinary LUMA functions describe a component tree, attach LUMA function callbacks and bind controls to reactive state.

A small app:

```luma
let count = state(0)
function add_one()
    count.update(count.value + 1)
end
show(window({title: "Counter", width: 640, height: 420},
    column([
        heading("Counter", {size: 28}),
        label("Current count: ", count),
        button("Add one", add_one)
    ])))
```

The same LUMA parser and interpreter execute the application logic. The UI adapter supplies native component constructors and a platform renderer; UI code is not translated into Python source. See the calculator, notes and task-manager projects in examples/ui.
