# Forum database schema

The forum uses Cloudflare D1, a managed SQLite database. The production database is connected to the Pages Function through the `FORUM_DB` binding.

## Tables

| Table | Purpose |
|---|---|
| `users` | Usernames, email addresses, password hash/salt, verification status, biography and creation time. |
| `sessions` | Hashed session tokens, owning user and expiry time. |
| `categories` | Category slug, name, description, color and sort order. |
| `topics` | Topic title, category, author, pinned flag, counters and timestamps. |
| `posts` | First posts and replies, each linked to a topic and author. |
| `topic_likes` | One row per user/topic like; the pair is the primary key. |
| `email_verification_tokens` | Hashed one-time verification tokens and expiry time. |
| `password_reset_tokens` | Hashed one-time password reset tokens and expiry time. |

Foreign keys connect topics and posts to their owners/categories. Deleting a topic cascades to its posts and likes; deleting a user cascades to sessions and likes. The current account interface does not expose user deletion.

## Migrations

SQL migrations are stored in `migrations/forum/`:

- `0001_forum.sql` creates the core tables and seeds the six default categories.
- `0002_email_verification.sql` adds email verification state and token storage.
- `0003_password_reset.sql` adds password-reset token storage.

Apply migrations to the intended D1 database before deploying API code that expects the new columns/tables. Keep migrations ordered and do not manually delete production data to resolve a schema mismatch.

## Data handling

Passwords and one-time tokens are stored as derived hashes, not raw values. Session records contain a hash of the browser's opaque session token. Topic and post bodies are plain text. The application uses prepared statements with bound parameters for user-supplied values.
