# LUMA website

This is a standalone static website. It is intentionally kept in `website/` so it can be deployed independently from the language source code.

## Preview locally

From the repository root:

```bash
python -m http.server 8080 --directory website
```

Open `http://localhost:8080`.

## Deploy with Cloudflare Pages

Create a Pages project connected to this GitHub repository and use:

- **Production branch:** `main` (or the branch selected for the website release)
- **Build command:** leave empty
- **Build output directory:** `website`
- **Root directory:** leave empty

The site is plain HTML, CSS, and JavaScript; no build step or runtime secrets are required.

## Release data

The downloads page reads the latest stable GitHub Release from the public GitHub API at runtime. It only enables direct download links for assets actually attached to that release. Expected package names:

- `luma-<version>-Windows-X64-setup.exe`
- `luma-<version>-macOS-ARM64.pkg`
- `luma-<version>-Linux-X64.tar.gz`

Matching `.sha256` sidecar assets are linked when present. If there is no stable release yet, the page clearly shows preview status and links to the repository releases page instead of presenting temporary CI artifacts as public installers.

## Custom domain

After the Pages project is created, attach the chosen domain/subdomain in Cloudflare Pages → Custom domains. No domain is assumed or configured by this repository.
