# std.ai

Import with `import std.ai`. The module exposes an OpenAI-compatible API client and vector similarity helper.

## Configuration

Create an assistant with an object:

```luma
import std.ai
let bot = std.ai.assistant({
    model: "your-provider-model",
    base_url: "https://api.openai.com/v1",
    api_key_env: "OPENAI_API_KEY",
    instructions: "You are a concise assistant.",
    timeout: 30,
    retries: 1,
    temperature: 0.7,
    max_tokens: 1024,
})
```

Required: a model name either in the object or in `LUMA_AI_MODEL`. Default base URL is the OpenAI API URL. The API key is read from the environment variable named by `api_key_env`, defaulting to `OPENAI_API_KEY`. A project-root `.env` file is loaded if present; existing process variables are not overwritten.

- `timeout`: 1–300 seconds; default 30.
- `retries`: 0–5; default 1. Selected transient HTTP/network failures are retried.
- `temperature`: default 0.7.
- `max_tokens`: default 1024.

## Assistant methods and properties

| Member | Arguments | Result |
|---|---|---|
| `ask(prompt)` | 1 | Chat completion text; adds user/assistant turns to history |
| `ask_safe(prompt)` | 1 | Object `{ok, text, usage}` or `{ok, error}`; does not throw ordinary request failures |
| `ask_json(prompt)` | 1 | Requests JSON-object response and parses it |
| `stream(prompt, callback)` | 2 | Streams text chunks to a LUMA callback and returns complete text |
| `embed(text_or_list)` | 1 | Embedding vector, or list of vectors |
| `vision(prompt, image_path)` | 2 | Ask about a project-local PNG/JPEG/WebP/GIF image |
| `clear()` | 0 | Clear conversation history |
| `messages` | property | Copy of conversation message history |
| `usage` | property | Copy of most recent usage object |
| `model` | property | Configured model name |

Image input is limited to 8 MiB and supported image MIME types. File paths must remain under the project root. Chat/embedding requests use OpenAI-compatible endpoint paths and response shapes; other providers must implement compatible APIs.

`stream` calls the supplied callback with each text chunk. `ask` and `ask_json` update history; `vision` returns the response but does not append it to history. Network responses are capped at 8 MiB.

## Similarity

`std.ai.similarity(a, b)` calculates cosine similarity for equal-length, non-empty numeric vectors. It returns 0 if either vector has zero magnitude.

```luma
let answer = bot.ask("Explain recursion in one sentence.")
say answer
bot.clear()
```

Never hard-code API keys in source files or commit `.env`. Provider usage may incur charges under the provider's account; LUMA itself does not provide model hosting.
