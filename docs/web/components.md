# LUMA Web components

LUMA Web components are reusable server-side functions. They run in the LUMA interpreter while a request is being rendered and return a value that the HTML renderer understands. They are not browser components and are not hydrated in the browser.

## Define a component

A component is an ordinary LUMA function. Register it with `component(name, handler)`:

```luma
function Badge(props, children)
    return element("span", {class: "badge"}, [
        props.label,
        children
    ])
end

component("Badge", Badge)
```

Component names must start with an uppercase ASCII letter and may contain letters, numbers, and underscores (up to 64 characters). Names are unique within one LUMA Web application. A handler must be a LUMA function; numbers, strings, and native functions are rejected during registration.

## Render a component

Call `use_component(name, props, children)` where you want its output:

```luma
function home(request)
    let badge = use_component("Badge", {label: "New"},
        element("strong", {}, ["Just added"])
    )
    return page("Catalog", element("main", {}, [badge]))
end

route("/", home)
```

The arguments are:

| Argument | Meaning |
| --- | --- |
| `name` | Exact registered component name |
| `props` | Optional object passed as the first function argument; defaults to an empty object |
| `children` | Optional child value passed as the second function argument; omitted means an empty list |

A single child is wrapped as a one-item list. A list of children is passed through as the children list. Inside the component, access properties with ordinary LUMA object access, for example `props.label`.

## Nesting and composition

Components can call other registered components. This makes it possible to compose page sections, cards, badges, navigation elements, and other reusable server-rendered structures.

```luma
function Badge(props, children)
    return element("span", {class: "badge"}, [props.text, children])
end
component("Badge", Badge)

function Panel(props, children)
    return element("section", {class: "panel"}, [
        element("h2", {}, [props.title]),
        use_component("Badge", {text: props.status}, children)
    ])
end
component("Panel", Panel)
```

Component nesting is limited to 32 active component calls. This bounds accidental or intentional recursive component trees and produces a clear runtime error when exceeded.

## Return values

A component may return:
- An `element(...)` result.
- A list or tuple of renderable child values.
- Text, numbers, booleans, or `nil`.

An ordinary object/dictionary is not itself renderable. Put its values into element children or return an element tree instead.

The standard renderer escapes text and attribute values. Use `textContent`-style output for user-provided text; raw HTML injection is not part of this component API.

## Styling

Styles are currently application-wide. Use predictable component class names such as `product-card__title` or `site-nav__item` to avoid collisions. Named design tokens can be declared with `theme(name, tokens)` and selected through the `theme` page option; see [Design tokens and themes](design-tokens-and-themes.md).

## Server and browser boundary

The component function runs on the server for each request that renders it. It does not create a persistent browser-side component instance. Browser behavior is implemented separately with JavaScript and the `window.luma` helpers documented in [Browser runtime](browser-runtime.md).

Current limitations:
- No client-side LUMA execution or hydration.
- No virtual DOM or keyed component reconciliation.
- No automatic component-scoped CSS.
- No implicit browser event handlers in LUMA element attributes.
- Component state is not persisted between requests; use the database or another explicit storage mechanism for persistent data.

## Related references

- [Templates and element trees](templates.md)
- [Styling](styling.md)
- [Design tokens and themes](design-tokens-and-themes.md)
- [Browser runtime](browser-runtime.md)
