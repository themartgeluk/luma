# AI security and limitations

Keep API credentials in environment variables or an untracked `.env`; do not commit secrets. Provider calls use HTTPS by default, configurable timeouts, limited retries and response-size bounds. AI error responses expose the HTTP status but not the raw provider response body. Image, CSV, model and vector database paths are confined to the project root.

AI-generated text is untrusted data. LUMA AI does not execute generated code and does not include an autonomous agent or arbitrary tool runner. No unrestricted shell, filesystem, or network tools are exposed to models. Streaming callbacks are explicitly supplied by the program and run synchronously in the current interpreter.

The runtime is synchronous and Python-backed. No GPU backend, general tensor/autograd system, pretrained model runtime, local model download/discovery, transformer training, or vendor-specific adapter beyond the OpenAI-compatible protocol is included.
