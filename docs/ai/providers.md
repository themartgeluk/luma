# Provider integrations

The first release implements one adapter contract: OpenAI-compatible HTTP endpoints. It uses `POST /chat/completions`, `POST /embeddings`, and `GET /models` for CLI discovery. The API key environment variable defaults to `OPENAI_API_KEY`; the endpoint defaults to `https://api.openai.com/v1`.

Set `base_url` on `std.ai.assistant` or use `LUMA_AI_BASE_URL` to target a local inference server that implements the same API. A local endpoint may omit authentication. The model identifier is configured explicitly; the runtime does not download weights or discover locally installed model files.

Requests have a configurable 1–300 second timeout, 0–5 retries for transient errors, an 8 MiB response limit for non-streaming requests, and bounded image inputs. SSE streaming uses a LUMA callback. Other vendor-specific APIs are not implemented or claimed as supported.
