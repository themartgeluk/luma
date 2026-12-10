# Language Server

The server speaks JSON-RPC 2.0 over stdio using standard Content-Length framing. Configure editors to launch `luma lsp`.

Implemented capabilities: open/change/close notifications, full and ranged incremental document changes, diagnostics, completion, hover, go-to-definition, find references, rename, document/workspace symbols, signature help, formatting and quick-fix code actions to suppress a lint rule on the affected line. Diagnostics and symbols reuse the LUMA lexer/parser/AST. Incomplete text is caught and reported as a syntax diagnostic.

Current boundaries: semantic analysis is intentionally conservative; project-wide cross-file indexing, precise lexical-scope resolution and code actions are future work. References/rename currently operate on identifier text in the active document, so review edits before applying them.