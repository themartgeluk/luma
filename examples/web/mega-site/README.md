# LUMA Mega Site

A multi-page showcase website built with the native LUMA Web framework. All page structure, routes, reusable components and styling are authored in LUMA.

## Run locally

From the LUMA repository root, install the project in editable mode if needed:

```bash
pip install -e .
cd examples/web/mega-site
luma web dev
```

Open the local address printed by the server (normally http://localhost:3000).

## Build

```bash
luma web build
luma web start
```

## Pages

- `/` — Home
- `/language` — Language overview
- `/platform` — LUMA ecosystem
- `/docs` — Documentation hub
- `/start` — Quick start
- `/about` — About the project

This project intentionally uses the documented server-rendered LUMA Web API: `route`, `page`, `element`, `style` and `css`. Browser-side LUMA execution is not assumed.
