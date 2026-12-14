# LUMA website overview

The public LUMA website is a static site hosted by Cloudflare Pages. The current public address is [luma-downloads.pages.dev](https://luma-downloads.pages.dev). The site is part of the LUMA repository, under `website/`; it is not a separate application or a second codebase.

## Pages

| URL | Purpose |
|---|---|
| `/` or `index.html` | LUMA introduction, language overview and links to the main sections. |
| `downloads.html` | Finds the latest GitHub Release and displays matching platform assets. |
| `docs.html` | In-site documentation browser with grouped navigation and search. |
| `forum.html` | Community forum interface. |
| `styles.css` | Shared layout, typography, responsive styles and page-specific styling. |
| `app.js` | Shared navigation behavior and GitHub release lookup for the homepage/downloads page. |
| `docs.js` | Documentation index, search, Markdown rendering and page loading. |
| `forum.js` | Forum interface and requests to the Pages Functions API. |

The site uses ordinary HTML, CSS and browser JavaScript. It does not use a client-side framework or a build step. Cloudflare Pages publishes the `website` directory as its output directory.

## Request flow

The homepage and downloads page are static files. The documentation page loads Markdown files from the LUMA repository's raw source branch and renders them inside the documentation layout. The forum page sends same-origin requests to `/api/*`; Cloudflare Pages Functions handles those requests and uses the configured D1 database.

The forum is therefore the only part of the public site that needs a server-side API and persistent database. The download page reads public release metadata from GitHub; it does not store release files on the LUMA website host.

## Source and deployment

- Repository: [themartgeluk/luma](https://github.com/themartgeluk/luma)
- Production branch: `phase-29-download-website`
- Site directory: `website/`
- Pages project: `luma-downloads`
- Production address: [https://luma-downloads.pages.dev](https://luma-downloads.pages.dev)

Changes merged into the production branch trigger a Cloudflare Pages deployment. Pull requests receive preview deployments so the website can be checked before release.
