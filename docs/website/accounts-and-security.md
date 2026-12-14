# Forum accounts and security

Forum accounts are separate from GitHub accounts. Registration is performed on the LUMA forum and stored in the LUMA D1 database.

## Registration and email verification

Registration asks for a username, email address and password.

- Usernames are 3–24 characters and may contain letters, numbers and underscores.
- Email addresses are normalized to lowercase for lookup.
- Passwords must be 10–128 characters.
- A random 16-byte salt is generated for each account.
- The password is processed with PBKDF2-HMAC-SHA-256 using 100,000 iterations, matching the Cloudflare Workers WebCrypto limit used by this deployment.
- The password itself is never stored in the database.

New accounts start with `email_verified = 0`. The API creates a random verification token, stores only its SHA-256 hash and emails the link using Resend. Verification links expire after 24 hours and are single-use. A user must verify their email before signing in.

The configured sender address and API credential are Cloudflare Pages environment settings. The Resend API key is a secret and must never be placed in frontend JavaScript, committed to Git, or shared in a forum post.

## Login sessions

After successful login, the server creates a random session token. The browser receives it in an HttpOnly, Secure, SameSite=Lax cookie. Only the SHA-256 hash of the token is stored in D1. The session lifetime is 30 days.

The browser JavaScript cannot read the HttpOnly cookie. The browser sends it automatically with same-origin requests. Logout deletes the matching session record and expires the cookie.

## Password reset

The forgot-password endpoint responds with a generic message so the page does not reveal whether an email address has an account. For a verified account, the server creates a random reset token, stores only its SHA-256 hash and emails a reset link. Reset tokens expire after one hour.

A successful reset generates a new password salt and hash, deletes the reset token and invalidates all sessions for that account. The user must sign in again with the new password.

## Security boundaries and current gaps

The API checks the request origin, validates input lengths, uses parameterized D1 queries, hashes password/session/reset/verification secrets, and sets security-related response headers. Unexpected API errors are logged server-side and returned as JSON errors.

These measures do not make the forum a fully hardened large-scale community service. The current implementation does not include a complete moderation/reporting system, configurable rate limiting, bot challenges, account deletion, profile editing, audit history or a formal abuse-response workflow. Avoid posting sensitive information and treat public forum content as public.
