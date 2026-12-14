# Page document options

The `page` native function accepts either its original two arguments or an optional third options object:

```luma
return page("My website", element("main", {}, [
    element("h1", {}, ["Welcome"])
]), {
    lang: "en",
    description: "A short summary for search engines and link previews.",
    theme_color: "#14243a",
    body_class: "site-shell",
    favicon: "/favicon.svg",
    stylesheets: ["/css/site.css"],
    scripts: ["/js/site.js"]
})
```

All options are optional. Existing calls such as `page("Home", body)` continue to work.

| Option | Type | Output |
|---|---|---|
| `lang` | string | Sets the document's `<html lang>` attribute. Defaults to `en`. |
| `description` | string | Adds a description meta tag. |
| `theme_color` | string | Adds the browser theme-color meta tag. |
| `body_class` | string | Sets a class on the document body. |
| `favicon` | local path | Adds a favicon link. |
| `stylesheets` | list of local paths | Adds stylesheet links in the document head. |
| `scripts` | list of local paths | Adds deferred script tags after the LUMA browser runtime. |

## Local assets

Asset paths must start with one slash, for example `/css/site.css`. Remote URLs, protocol-relative URLs, and backslashes are rejected. Put files in the project's `public/` directory: `public/css/site.css` is served at `/css/site.css`.

The framework HTML-escapes attribute values when rendering the document. These options add document metadata and asset references; they do not compile LUMA into browser JavaScript or add client-side hydration. Browser-side behavior still runs in ordinary JavaScript through the existing LUMA Web client runtime.

A local path is validated as a same-origin path when the page is defined; the file itself is resolved from `public/` when the browser requests it. A missing file therefore produces the normal static-file not-found response.

## Inline element styles

An element's `style` attribute can also be an object. LUMA converts camelCase property names to CSS kebab-case:

```luma
element("section", {
    style: {
        backgroundColor: "#14243a",
        color: "white",
        padding: "2rem",
        borderRadius: "1rem"
    }
}, ["A styled section"])
```

Inline style objects accept string or numeric values. Property names are validated and values containing markup delimiters, declaration separators, JavaScript URLs, or CSS expression syntax are rejected. For larger stylesheets, prefer the `style(selector, values)` helper or a file in `public/`.

## Compatibility and errors

The third argument is optional, so current projects do not need to change. Unknown option names, invalid language tags, non-string text options, and non-local asset paths raise a validation error while the app is loading or handling the page.
