# LUMA website

This is the LUMA website and community forum. Static pages live in `website/`; Cloudflare Pages Functions live in the repository-root `functions/` directory so the Pages runtime can execute the forum API.

## Preview locally

From the repository root:

```bash
python -m http.server 8080 --directory website
```

Open `http://localhost:8080`.

## Deploy with Cloudflare Pages

Create a Pages project connected to this GitHub repository and use:

- **Production branch:** `phase-29-download-website` (the current website release branch)
- **Build command:** `python scripts/build_website.py`
- **Build output directory:** `website`

The build command pre-renders every page in the documentation catalogue to standalone HTML under `website/reference/`, and generates `website/robots.txt` plus a sitemap containing the public pages and all generated documentation URLs. The Python script uses only the standard library. Do not clear the build command: without it, the generated crawler-readable documentation and sitemap will not be published.
- **Root directory:** leave empty

The site uses plain HTML, CSS and JavaScript. The forum API runs through Cloudflare Pages Functions and requires the `FORUM_DB` D1 binding on both production and preview environments.

## Release data

The downloads page reads the latest stable GitHub Release from the public GitHub API at runtime. It only enables direct download links for assets actually attached to that release. Expected package names:

- `luma-<version>-Windows-X64-setup.exe`
- `luma-<version>-macOS-ARM64.pkg`
- `luma-<version>-Linux-X64.tar.gz`

Matching `.sha256` sidecar assets are linked when present. If there is no stable release yet, the page clearly shows preview status and links to the repository releases page instead of presenting temporary CI artifacts as public installers.

## Custom domain

After the Pages project is created, attach the chosen domain/subdomain in Cloudflare Pages → Custom domains. No domain is assumed or configured by this repository.

## Community forum

The forum is available at `/forum.html`. It supports account registration/login, topic creation, replies, likes, categories, search and latest/top sorting. Accounts, sessions, topics and posts are stored in the Cloudflare D1 database named `luma-forum` (EU jurisdiction).

The Pages project must bind D1 as `FORUM_DB` in both production and preview deployments. The binding is configured on the existing `luma-downloads` Pages project. The schema and starter categories are defined in `migrations/forum/0001_forum.sql`; apply this migration before deploying the forum API.

Passwords are PBKDF2-SHA-256 hashed with a per-user random salt. Session tokens are random, stored only as SHA-256 hashes, and sent in Secure, HttpOnly, SameSite=Lax cookies. The forum currently includes email verification and password reset. Profile editing, moderation tools and automated spam/rate-limit controls are not yet included; add those before opening the forum to a large public audience.

### Email verification and password reset (Resend)

New forum registrations must verify their email before they can log in. Verification links expire after 24 hours and are single-use. The resend-confirmation endpoint is available from the sign-up confirmation screen.

Configure these variables in Cloudflare Pages → `luma-downloads` → Settings → Variables and Secrets, for both Production and Preview:
- `RESEND_API_KEY`: create a Resend API key and add it as an encrypted **Secret**. Never commit it or put it in browser JavaScript.
- `RESEND_FROM_EMAIL`: sender identity, for example `LUMA Forum <hello@your-verified-domain.example>`. This is a regular text variable, not a secret.

In Resend, verify the sending domain and publish the DNS records Resend provides before sending to forum members. For initial testing, Resend's `onboarding@resend.dev` sender is restricted to the email address associated with the Resend account; use a verified domain for sending to other recipients. After saving the Cloudflare variables, redeploy the Pages project so the Functions runtime receives them.

Database migration `migrations/forum/0002_email_verification.sql` adds the verification flag and one-time verification token table. Migration `migrations/forum/0003_password_reset.sql` adds the one-time password reset token table. Reset links expire after one hour, are single-use, and resetting a password invalidates all existing sessions.
