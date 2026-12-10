# Styling

Use style(selector, object) for generated CSS declarations:

    style(":root", {fontFamily: "system-ui", colorScheme: "light dark"})
    style(".card", {padding: "1.25rem", borderRadius: "12px", background: "var(--surface)"})
    css(":root { --surface: #151515; --accent: #ff8a32; }")

Property names use camelCase in LUMA and are converted to kebab-case. Values are CSS values authored by the developer. The css function is an escape hatch for complete CSS source; it is inserted as authored and must not contain a closing style tag.

Styles are currently application-global. Component-scoped CSS naming conventions can be implemented by using unique class names. CSS variables and media-query source are supported through css. Theme switching and automatic dark-mode generation are not built into this first release.
