# LUMA Web design tokens and themes

LUMA Web provides a `theme(name, tokens)` declaration for reusable design values. Declare themes at application startup, then select one for a page with the `theme` page option.

```luma
theme("ocean", {
    colors: {
        primary: "#1463ff",
        surface: "#ffffff",
        text: "#172033"
    },
    spacing: {
        small: "0.5rem",
        medium: "1rem",
        large: "2rem"
    },
    radii: {
        card: "1rem",
        pill: "999px"
    },
    fonts: {
        body: "system-ui, sans-serif",
        heading: "Georgia, serif"
    },
    shadows: {
        card: "0 8px 24px rgba(0, 0, 0, 0.12)"
    },
    sizes: {
        content: "72rem"
    }
})

function home(request)
    return page("Ocean", element("main", {class: "page"}, [
        element("h1", {}, ["A themed page"])
    ]), {theme: "ocean"})
end

route("/", home)

style(".page", {
    color: "var(--luma-color-text)",
    background: "var(--luma-color-surface)",
    maxWidth: "var(--luma-size-content)",
    margin: "0 auto",
    padding: "var(--luma-space-large)",
    fontFamily: "var(--luma-font-body)"
})
```

## Supported token groups

| Group | CSS variable prefix | Example |
|---|---|---|
| `colors` | `--luma-color-` | `colors.primary` → `--luma-color-primary` |
| `spacing` | `--luma-space-` | `spacing.large` → `--luma-space-large` |
| `radii` | `--luma-radius-` | `radii.card` → `--luma-radius-card` |
| `fonts` | `--luma-font-` | `fonts.body` → `--luma-font-body` |
| `shadows` | `--luma-shadow-` | `shadows.card` → `--luma-shadow-card` |
| `sizes` | `--luma-size-` | `sizes.content` → `--luma-size-content` |

Token names may contain letters, numbers, underscores, and hyphens, and must start with a letter. Values must be strings or numbers. Values containing declaration delimiters, markup delimiters, CSS escapes, JavaScript URLs, `url()`, or `expression()` are rejected.

## Selecting a theme

Add `theme: "ocean"` to the optional third argument of `page()`. The framework emits `data-luma-theme="ocean"` on the root HTML element. The generated custom properties are scoped to that theme selector. If no theme is selected, the page has no `data-luma-theme` attribute.

A theme name can only be declared once in an application. This avoids silently replacing token sets. To support multiple visual themes, declare each with a distinct name and select the desired name per page.

## Current scope

This feature supplies design tokens as CSS custom properties. It does not automatically style elements, generate component CSS, or add a visual editor. Use the existing `style()` helper or stylesheets in `public/` to consume the tokens.
