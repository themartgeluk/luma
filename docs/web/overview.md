# LUMA Web overview

LUMA Web is the official server-rendered web framework shipped with LUMA 0.5.0. It uses the existing LUMA parser, interpreter, module loader and package manager. It does not introduce a second language or pretend that server-side LUMA executes in a browser.

## Architecture

- LUMA source declares route handlers as ordinary LUMA functions.
- The web runtime registers native functions such as route, page, element, api, style, sqlite and csrf in the application's interpreter.
- A threaded Python HTTP server adapts HTTP requests into LUMA request objects and invokes registered LUMA functions.
- HTML is generated from element trees; text and attribute values are escaped.
- Browser JavaScript is a separate helper runtime exposed as `window.luma`. It provides same-origin fetch/JSON helpers, delegated events, reactive state, text/value bindings, component mounting/cleanup, and scoped reactive render regions. It never evaluates LUMA source.
- SQLite is accessed through native adapters. Values are bound as SQL parameters.

## Project structure

    my-site/
      luma.toml
      luma.lock
      src/main.luma
      src/routes/
      src/components/
      src/styles/
      public/
      tests/

The first release uses a single application entry file. Additional modules can be imported with the existing LUMA module system.

## Current boundaries

The initial release is server-rendered. It supports reusable components as LUMA functions, with browser-side lifecycle and reactive DOM helpers. `luma.render()` updates the contents of a selected region when its state dependencies change; it does not implement virtual-DOM diffing, keyed reconciliation, hydration, or browser-side LUMA execution.

Use browser JavaScript for client-only behavior and call server APIs through `window.luma.fetch()` or `window.luma.json()`. The full browser API, including component lifecycle and reactive rendering, is documented in [Browser runtime](browser-runtime.md).

## Document metadata and assets

The `page(title, body, options)` function accepts an optional third object for the document language, description, browser theme color, body class, favicon, stylesheets, and deferred scripts. Asset paths must be local paths served from `public/`. See [Page document options](page-document-options.md) for the complete option reference and examples.


## Design tokens and themes

Use `theme(name, tokens)` to define named color, spacing, radius, font, shadow, and size tokens as CSS custom properties. Select a theme on an individual page with the `theme` option in `page(title, body, options)`. See [Design tokens and themes](design-tokens-and-themes.md) for the token groups, generated variable names, validation rules, and examples.


Component API details: [registration, props, children, nesting, and return values](components.md).


HTTP response construction, status validation, and safe custom headers are covered in [HTTP responses and headers](http-responses.md).


Request parsing, cookies, headers, repeated query/form values, and input limits are documented in [HTTP requests and request data](http-requests.md).


Cookie response helpers, validation, expiry, and deletion are documented in [HTTP cookies](http-cookies.md).


HTTP method matching, HEAD fallback, OPTIONS responses, and 405 handling are documented in [HTTP routing semantics](http-routing.md).


Static asset ETags, Last-Modified validators, and conditional 304 responses are documented in [Static asset caching](static-caching.md).
