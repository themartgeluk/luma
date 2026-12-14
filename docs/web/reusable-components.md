# Reusable LUMA Web components

LUMA Web components are ordinary LUMA functions registered under a capitalized name. A component receives two arguments:

1. `props`: an object containing the component's named inputs.
2. `children`: a list containing the child content passed by its caller.

Register a function with `component(name, function)`, then render it with `use_component(name, props, children)`.

## Define and use a component

```luma
function card(props, children)
    return element("article", {class: "card"}, [
        element("h2", {}, [props.title]),
        element("div", {class: "card-content"}, children)
    ])
end

component("Card", card)

function home(request)
    return page("Component example",
        use_component("Card", {title: "News"}, [
            element("p", {}, ["A reusable card component."])
        ])
    )
end

route("/", home)
```

The component function returns the same safe element tree used by `element()`. Text and attribute values are HTML-escaped by the normal renderer.

## Nested components

Components can use other registered components. Register each component before it is first rendered.

```luma
function badge(props, children)
    return element("span", {class: "badge"}, children)
end
component("Badge", badge)

function card(props, children)
    return element("article", {class: "card"}, [
        element("h2", {}, [props.title]),
        use_component("Badge", {}, ["Featured"]),
        children
    ])
end
component("Card", card)
```

## API reference

### `component(name, handler)`

Registers a component function.

- `name` must begin with an uppercase letter and may contain letters, numbers, and underscores.
- `handler` is a LUMA function that accepts `props` and `children`.
- Registering the same name twice is an error.
- The function returns the registered name.

### `use_component(name, props, children)`

Creates the component's output by invoking its registered LUMA function.

- `name` is the exact registered name.
- `props` is optional and defaults to an empty object.
- `children` is optional. A single child is normalized to a one-item list; a list remains a list.
- The handler may return an element, a list/tuple of renderable values, text, a number, a boolean, or `nil`.
- Unknown names and non-object props are errors.

## Safety and execution model

Components execute on the server as part of the current request. They do not execute in the browser and do not provide hydration, browser-side state, or a virtual DOM. Use the existing browser JavaScript runtime and API routes for client-side interactions.

Component calls are limited to 32 nested invocations per request to stop accidental infinite recursion. The nesting counter is request-thread-local, so concurrent requests do not share component depth. Component output still passes through the regular HTML renderer, including tag/attribute validation and escaping.

## Styling

Keep structure in the component and styling in your theme tokens, `style()`, or CSS files under `public/`. Pass modifier classes or simple variant props when a component needs alternate appearances:

```luma
function button(props, children)
    let variant = props.variant
    if variant == nil
        variant = "primary"
    end
    return element("button", {
        type: props.type,
        class: "button button-" + variant,
        disabled: props.disabled
    }, children)
end
component("Button", button)
```

The component API deliberately stays small: it composes existing LUMA functions and safe HTML element trees rather than introducing a second template language.
