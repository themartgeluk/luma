# Forum API reference

The forum API is implemented as a Cloudflare Pages Function in `functions/api/[[path]].js`. All routes are same-origin and begin with `/api`. JSON endpoints accept and return JSON unless the route redirects.

## Health and categories

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Returns `{ "ok": true }` when the database binding is configured. |
| GET | `/api/categories` | Returns categories ordered by their configured sort order. |

## Authentication

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/auth/me` | Returns the current session's user, or a null user. |
| POST | `/api/auth/register` | Creates an unverified account and sends an email verification link. |
| POST | `/api/auth/login` | Verifies credentials and creates a session cookie. |
| GET | `/api/auth/verify?token=…` | Verifies a one-time email token and redirects to the forum. |
| POST | `/api/auth/resend-verification` | Sends another verification email when the account requires it. |
| POST | `/api/auth/forgot-password` | Requests a password reset email. |
| POST | `/api/auth/reset-password` | Uses a valid reset token to set a new password. |
| POST | `/api/auth/logout` | Deletes the current session and clears the cookie. |

Registration body:

```json
{ "username": "sample_user", "email": "user@example.com", "password": "a-long-example-password" }
```

Login body:

```json
{ "identifier": "sample_user", "password": "a-long-example-password" }
```

Do not use the example password on a real account.

## Topics and posts

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/topics?sort=latest&category=help&q=search` | Lists up to 60 topics. `sort` is `latest` or `top`; category and query are optional. |
| GET | `/api/topics/{topicId}` | Returns one topic, its posts and whether the current user liked it. |
| POST | `/api/topics` | Creates a topic and its first post. Requires sign-in. |
| POST | `/api/topics/{topicId}/replies` | Adds a reply. Requires sign-in. |
| POST | `/api/topics/{topicId}/like` | Toggles the current user's like. Requires sign-in. |

Create-topic body:

```json
{ "category": "help", "title": "How do I run a project?", "body": "I have installed LUMA and want to run my first project." }
```

Reply body:

```json
{ "body": "Run the project from its folder using the documented LUMA command." }
```

## Response and error behavior

Successful responses use JSON objects. Errors use a JSON error message and an appropriate HTTP status. Common statuses include 400 for invalid input, 401 for a missing/invalid sign-in, 403 for a disallowed origin or unverified account, 404 for an unknown route/topic, 409 for a duplicate username/email, 503 for missing database/email service configuration and 500 for an unexpected server error.

The API rejects requests from unapproved origins and requires the `FORUM_DB` D1 binding. The exact response shape may evolve; check the current implementation before building an external client against this API.
