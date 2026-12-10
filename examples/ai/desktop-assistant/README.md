# LUMA AI Desktop Assistant

A real LUMA UI desktop chat client backed by an OpenAI-compatible provider. Install LUMA with Python Tcl/Tk support, copy `.env.example` to `.env`, set `OPENAI_API_KEY` and `LUMA_AI_MODEL`, then run `luma app run` from this folder. Conversation history is persisted locally in `assistant-history.json`. The app uses `ask_safe` to show provider errors in the UI. No simulated AI replies are included.
