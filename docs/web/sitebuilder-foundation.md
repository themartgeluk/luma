# LUMA Sitebuilder Foundation

This document describes the first Sitebuilder foundation milestone. It is intentionally limited to behavior implemented in the current runtime; planned browser rendering and reactive components are not presented as existing features.

## Page documents

The `page` native function accepts two required arguments and one optional options object:

```luma
page(title, body, options)
```

- `title`: document title. The renderer escapes it before writing the HTML title element.
- `body`: an element tree, string, or list of renderable values.
- `options`: optional object controlling document metadata and asset references.

Supported options:

| Option | Type | Purpose |
| --- | --- | --- |
| `lang` | string | HTML document language, default `en` |
| `description` | string | Search/social snippet metadata |
| `theme_color` | string | Browser theme-color metadata |
| `stylesheets` | string or list | Stylesheet URLs inserted in the document head |
| `scripts` | string or list | Deferred script URLs inserted before the LUMA client runtime |
| `favicon` | string | Favicon URL |
| `canonical` | string | Canonical page URL |
| `robots` | string | Robots indexing directives |
| `og_title` | string | Open Graph title |
| `og_description` | string | Open Graph description |
| `og_image` | string | Open Graph image URL |

Example:

```luma
function home(request)
    let content = element("main", {class: "site-shell"}, [
        element("h1", {}, ["A site made with LUMA"]),
        element("p", {}, ["Semantic HTML, server-rendered by LUMA."])
    ])
    return page("My LUMA site", content, {
        lang: "en",
        description: "A small example of a LUMA-powered website.",
        theme_color: "#172554",
        favicon: "/favicon.svg",
        canonical: "https://example.com/",
        robots: "index,follow",
        og_title: "My LUMA site",
        og_description: "A LUMA-powered website.",
        og_image: "/social-card.png",
        stylesheets: ["/assets/site.css"],
        scripts: ["/assets/site.js"]
    })
end

route("/", home)
```

Asset files belong in the project's `public/` directory and are served from the site root. For example, `public/assets/site.css` is available at `/assets/site.css`.

## HTML attribute behavior

The renderer escapes text nodes and quoted attribute values. Event-handler attributes beginning with `on` are rejected when an element is created.

Boolean HTML attributes such as `disabled`, `required`, `checked`, and `hidden` render in HTML boolean form when true and are omitted when false or nil. True values for `aria-*` and `data-*` attributes render as the string `"true"`, which is appropriate for those attribute families.

The `srcdoc` attribute is rejected because it embeds an independent HTML document. Meta refresh redirects are rejected. URL-bearing attributes (`href`, `src`, `action`, `formaction`, `poster`, `cite`, `xlink:href`, `data`, and `manifest`) are checked during rendering. The `srcset` candidate URLs are validated individually. Safe relative URLs and HTTPS URLs are accepted. `mailto:` and `tel:` are accepted for links. Scriptable or local-file schemes, protocol-relative URLs, control characters, and backslashes are rejected.

Inline style attributes are checked for a small set of dangerous constructs, including scriptable and data URL schemes. For larger stylesheets, prefer the `style(selector, values)` and `css(text)` helpers. The CSS helper rejects style-tag termination, scriptable URL schemes, CSS expression syntax, and CSS imports.

## Security and compatibility

These checks are defense-in-depth, not a replacement for careful application design. Do not interpolate untrusted values into raw CSS. Prefer element attributes and escaped text nodes. Validate user input on the server and use parameterized SQL values.

The existing two-argument `page(title, body)` form remains valid. Existing route handlers, API handlers, server-side component functions, SQLite access, CSRF behavior, and the small browser runtime retain their existing interfaces.

## Current limitations

This milestone does not add client-side LUMA execution, hydration, a virtual DOM, automatic component state, or a static-site compiler. LUMA pages are still rendered on the server. JavaScript files referenced by `scripts` run in the browser as ordinary JavaScript; they do not execute LUMA source code.

The Sitebuilder roadmap continues with reusable component contracts, layout and design primitives, interaction APIs, and a production build pipeline. Each capability will be documented only after it exists and has tests.
