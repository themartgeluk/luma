# Website and forum troubleshooting

## Downloads page says no release is available

- Open the GitHub Releases page and confirm that a stable release is published.
- Confirm the release is not a draft or prerelease if the page is using the latest stable endpoint.
- Check that asset filenames match the patterns documented in the Downloads guide.
- If the GitHub API is temporarily unavailable, use the Releases page directly.

## Forum says the database is not configured

The Pages Function cannot see the `FORUM_DB` binding. Check the binding name and confirm it is configured for the correct Pages environment (Preview or Production).

## Registration says the confirmation email could not be sent

Check that `RESEND_API_KEY` is configured as a Cloudflare secret and `RESEND_FROM_EMAIL` is set to an allowed sender. Do not paste the API key into an issue or forum post. The account may exist even though the confirmation email failed; use the resend-confirmation option after fixing email configuration.

## Login says the email must be confirmed

Open the latest verification email and use its link before logging in. Verification links expire after 24 hours. If the link has expired, use the resend-confirmation action.

## Password reset link is invalid or expired

Reset links expire after one hour and are single-use. Request a new link from the forgot-password form. A successful reset signs out existing sessions.

## A forum action returns an internal error

The API returns JSON errors and logs unexpected exceptions in the Cloudflare Pages Function logs. Check the latest deployment and function logs. Never share session cookies, password reset tokens, verification links or API credentials while reporting the issue.

## A page looks old after a deployment

Check the Cloudflare Pages deployment list and confirm the latest production deployment completed successfully. Then reload the page. If a JavaScript file appears stale, check the deployed commit and browser cache.
