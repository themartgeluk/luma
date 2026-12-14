# LUMA Web browser runtime

LUMA Web renders pages on the server. The browser runtime is a separate JavaScript helper library exposed as `window.luma`; it does not execute LUMA source code, hydrate server components, or provide a virtual DOM.

The runtime is loaded automatically on rendered LUMA pages. Put your own browser code in `public/` and include it with the `scripts` page option:

```luma
function home(request)
    return page("Interactive page",
        element("main", {}, [
            element("input", {id: "name", value: "Guest"}),
            element("p", {}, ["Hello ", element("strong", {id: "name-preview"}, ["Guest"])])
        ]),
        {scripts: ["/app.js"]}
    )
end
route("/", home)
```

Static files in `public/` are served from the site root, so `public/app.js` is available as `/app.js`.

## API overview

| API | Purpose |
| --- | --- |
| `luma.fetch(url, options)` | Fetch with same-origin credentials by default |
| `luma.json(url, options)` | Fetch and parse a JSON response; throw a useful error for failed or invalid responses |
| `luma.on(selector, event, handler, options)` | Delegated DOM events; returns an unsubscribe function |
| `luma.state(initial, render)` | Small reactive state container |
| `state.get()` | Read current state |
| `state.set(valueOrUpdater)` | Replace state or update it from a function |
| `state.update(updater)` | Functional state update |
| `state.subscribe(callback, options)` | Subscribe to state changes; returns unsubscribe |
| `state.destroy()` | Stop notifications and clear subscribers |
| `luma.bindText(selector, state, root)` | Keep matching elements' `textContent` in sync |
| `luma.bindValue(selector, state, root)` | Two-way binding for text-like form controls |
| `luma.ready(callback)` | Run after the document is ready |

## Reactive state

Create state once and share it with bindings or event handlers:

```javascript
const count = window.luma.state(0);
count.subscribe(value => console.log("Count:", value));
count.set(1);
count.update(value => value + 1);
console.log(count.get()); // 2
```

An optional render callback can be passed as the second argument to `state(initial, render)`. It runs after every successful `set()` or `update()`, just as subscribers do.

`subscribe(callback, {immediate: true})` invokes the callback once immediately with the current value. The returned function unsubscribes. `destroy()` clears subscriptions and prevents future state changes; `get()` continues to return the last value.

## Bind text and form values

`bindText` writes with DOM `textContent`, not `innerHTML`, so state values are displayed as text rather than interpreted as markup.

```javascript
window.luma.ready(() => {
  const name = window.luma.state("Guest");
  const stopInput = window.luma.bindValue("#name", name);
  const stopPreview = window.luma.bindText("#name-preview", name);

  // Call stopInput() and stopPreview() if this UI is removed.
});
```

`bindValue` supports ordinary text inputs, textareas, and select controls. It listens to the `input` event and writes state changes back to every matching control. It is not a checkbox/radio checked-state binding.

Both binding functions accept either a CSS selector (matching all elements under the optional root) or a single DOM element. Each returns a cleanup function.

## Delegated events

Delegation works for elements added after the listener is registered:

```javascript
const stop = window.luma.on("[data-action='increment']", "click", (event, button) => {
  event.preventDefault();
  count.update(value => value + 1);
});

// Later, remove the listener:
// stop();
```

The optional fourth argument accepts `{root, listenerOptions}`. `root` limits event delegation to a document or element subtree. The returned cleanup function is safe to call more than once.

## JSON requests

```javascript
try {
  const data = await window.luma.json("/api/status");
  console.log(data);
} catch (error) {
  console.error(error.message);
}
```

The helper sends an `Accept: application/json` header unless one is already present, preserves same-origin credentials, parses the response body, and throws an `Error` when the response is not successful or contains invalid JSON. It does not automatically add a CSRF token to unsafe requests. For form posts, include the `csrf()` hidden field; for JSON requests, read that field and send its value in the `X-CSRF-Token` header.

For full control, use `luma.fetch` directly. It behaves like `fetch` with `credentials: "same-origin"` as the default; explicitly supplied options can override that default.

## Complete example

`public/app.js`:

```javascript
window.luma.ready(() => {
  const name = window.luma.state("Guest");
  const clicks = window.luma.state(0);

  window.luma.bindValue("#name", name);
  window.luma.bindText("#name-preview", name);
  window.luma.bindText("#click-count", clicks);

  window.luma.on("[data-action='increment']", "click", () => {
    clicks.update(value => value + 1);
  });
});
```

The LUMA page supplies matching elements and includes `{scripts: ["/app.js"]}` in its page options.

## Runtime boundaries

- Server-side LUMA functions and components still run on the server.
- Browser code is JavaScript served from `public/`; the runtime does not translate LUMA functions to JavaScript.
- There is no hydration, virtual DOM, component lifecycle framework, or automatic rerender of server-rendered HTML.
- State lives in the current browser page and is not persisted across reloads.
- Use API routes for server-side data changes and validate all untrusted input on the server.
- Keep secrets and privileged operations out of browser JavaScript.

The API is intentionally small and framework-neutral. It adds reactive state and DOM helpers without changing the existing server-rendering model.


## Component lifecycle with `luma.mount()`

Use `luma.mount(selector, setup, options)` when a browser-side component needs initialization and deterministic cleanup. The setup callback runs once for each matching element and receives that element. It may return a cleanup function.

```javascript
const components = window.luma.mount("[data-luma-component='counter']", element => {
  const count = window.luma.state(0);
  const stopText = window.luma.bindText("[data-count]", count, element);
  const stopClick = window.luma.on("[data-action='increment']", "click", () => {
    count.update(value => value + 1);
  }, {root: element});

  return () => {
    stopClick();
    stopText();
    count.destroy();
  };
});
```

By default, `mount()` scans the current document and watches for matching elements added or removed later with `MutationObserver`. Nested matching elements are initialized too. Moving an already-mounted element within the observed root does not initialize it twice.

### Lifecycle handle

The returned handle provides:

- `refresh()`: scan the observed root again and return the number of active mounted elements. Useful when observation is disabled or a nonstandard DOM integration is used.
- `destroy()`: disconnect the observer and call every remaining cleanup function. Safe to call more than once.
- `size`: number of currently mounted elements.
- `active`: whether the lifecycle manager is still active.

Options:

- `root`: an element or document to scan and observe. Defaults to `document`.
- `observe`: set to `false` to disable automatic DOM observation.
- `onError(error, element, phase)`: optional error callback for setup failures during DOM observation and cleanup failures. Without it, those errors are reported with `console.error`. Errors during the initial scan are thrown to the caller.

A setup callback must return either a cleanup function or nothing. Setup and cleanup callbacks are synchronous; asynchronous component lifecycle callbacks are not currently supported.

### Lifecycle responsibilities

Always clean up subscriptions, event listeners, timers, and other resources created by a component. For example, return the unsubscribe functions from `bindText`, `bindValue`, and `on` inside the component cleanup function. Destroy state objects owned by the component when they are no longer needed.

The lifecycle manager does not create DOM, render LUMA components in the browser, or automatically persist state. It manages setup and teardown for DOM elements that already exist in server-rendered HTML or are inserted by your own JavaScript.


## Reactive render regions with `luma.render()`

Use `luma.render(target, stateOrStates, renderFunction, options)` to keep a specific DOM region synchronized with one or more LUMA state objects. The render function receives the current state values as positional arguments, followed by the target element.

```javascript
const name = window.luma.state("Guest");
const visits = window.luma.state(0);

const view = window.luma.render("#profile-summary", [name, visits],
  (currentName, currentVisits) =>
    "Welcome, " + currentName + ". Visits: " + currentVisits
);

// State changes update only the contents of #profile-summary.
name.set("Taylor");
visits.update(value => value + 1);

// Stop future updates when the region is no longer needed.
view.destroy();
```

The target can be a CSS selector (all matching elements are updated) or a single DOM element. For a selector, the optional `options.root` scopes the lookup. The call throws if no target is found or if the dependencies are not valid LUMA state objects.

### Safe render output

The render function may return:
- A string, number, or bigint (inserted as a text node).
- A DOM Node or DocumentFragment.
- An array containing supported values.
- `null`, `undefined`, or booleans (rendered as nothing).

Strings are always inserted as text; they are never parsed as HTML. To create markup, build DOM nodes with `document.createElement()`, set text with `textContent`, and return those nodes. Unsupported objects cause a render error. The existing target contents are preserved if building a new render result fails.

For example:

```javascript
const list = window.luma.state(["Apples", "Pears"]);
const view = window.luma.render("#items", list, items => {
  const fragment = document.createDocumentFragment();
  for (const item of items) {
    const row = document.createElement("li");
    row.textContent = item;
    fragment.appendChild(row);
  }
  return fragment;
});
```

### Render handle and errors

The returned handle provides:
- `refresh()`: render the current values again and return the number of target elements.
- `destroy()`: unsubscribe from all state objects. Safe to call more than once.
- `active`: whether the render region is still subscribed.
- `targetCount`: number of elements selected when the region was created.

The optional `onError(error)` callback receives errors from later state-triggered renders and manual refreshes. Without it, errors are reported through `console.error`. Errors during the initial render are thrown to the caller. A failed render does not replace the target's previous contents.

### Rendering model and limitations

`luma.render()` replaces the contents of its selected target region when one of its dependencies changes. It does not diff individual child nodes, preserve child component identity, perform keyed reconciliation, or provide a virtual DOM. Keep render regions small and use `luma.bindText()` or `luma.bindValue()` for simple single-value bindings. Use `luma.mount()` for component setup and cleanup around DOM elements. When using both APIs, ensure a render region does not replace DOM nodes owned by a separate lifecycle manager unless that manager is intentionally destroyed first.
