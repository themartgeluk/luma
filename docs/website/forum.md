# LUMA community forum

The forum is served at `/forum.html`. It is a small discussion board for LUMA announcements, questions, language discussions, showcases, tutorials and feature ideas.

## Browsing discussions

The page loads categories and topics from the forum API. Visitors can:

- Browse all discussions or filter by category.
- Sort by **Latest** or **Top**.
- Search topic titles and post bodies.
- Open a topic to read its first post and replies.
- See the author, category, last update, like count and reply count.

The API returns at most 60 topics per list request. Latest sorting places pinned topics first, then orders by most recently updated. Top sorting orders by like count, then by update time.

## Creating and interacting

A signed-in member can:

- Create a topic by choosing a category, title and first post.
- Reply to an existing topic.
- Like a topic or remove their like.

Topic titles must contain 6–120 characters. The first post must contain 10–10,000 characters. Replies must contain at least 2 characters and may contain up to 10,000 characters. Topic and post text is displayed as text, not interpreted as HTML.

The current interface does not provide direct messages, file attachments, polls, profile editing, topic editing, post editing, user blocking, reporting or a moderator dashboard. Do not assume a feature exists because it is common on other forums.

## Categories

The initial categories are:

- Announcements
- Help & Support
- LUMA Programming
- Showcase
- Tutorials & Guides
- Feature Requests

Category names and display order are stored in D1, so the API supplies them to the browser.

## Community expectations

Keep posts relevant and respectful. Do not post passwords, API keys, private contact details or other sensitive information. If a post exposes a security issue, report it privately through the repository's issue/security process rather than publishing an exploit or secret in a public discussion.

The current forum is an early community feature. Moderation tools, reporting, rate limits and anti-spam controls are not yet implemented; public launch and growth should account for those gaps.
