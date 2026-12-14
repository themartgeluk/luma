# Website deployment and configuration

The LUMA website is deployed with Cloudflare Pages' Git integration.

## Pages project

| Setting | Value |
|---|---|
| Project | `luma-downloads` |
| Production branch | `phase-29-download-website` |
| Root directory | `/` |
| Build command | None |
| Output directory | `website` |

The project is static HTML/CSS/JavaScript plus a Pages Function for the forum API. A pull request gets a preview deployment. Merging into the production branch triggers a production deployment.

## D1 binding

The Pages Function expects a D1 database binding named `FORUM_DB`. Configure it for both Production and Preview environments. The database must contain the forum migrations before the API can serve requests.

The application should use the existing configured production database; do not create a replacement database just to deploy frontend-only changes.

## Email settings

The forum uses Resend for verification and password-reset email.

- `RESEND_API_KEY`: encrypted Cloudflare secret. Add or rotate it in Cloudflare Pages settings. Never commit or paste the value into source code.
- `RESEND_FROM_EMAIL`: plain-text environment variable containing the verified sender identity.

Set the variables in the environments where registration/reset should work. A missing or invalid email configuration causes the relevant email action to fail; the account may already have been created if the verification email send fails.

## Release lookup

The downloads page reads public GitHub Release metadata from the browser. It does not need a GitHub token or a Cloudflare secret. Keep the release repository name and filename patterns in `website/app.js` aligned with the release workflow.

## Safe deployment checklist

1. Review the pull request and its file changes.
2. Confirm JavaScript syntax checks pass.
3. Confirm the Cloudflare preview deployment succeeds.
4. Test the changed page and any affected API route in preview.
5. Merge only after the preview is acceptable.
6. Confirm the production deployment is successful.
7. For D1 changes, review and apply the migration to the correct environment before relying on the new schema.
