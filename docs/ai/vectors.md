# Vector storage

`std.vectors.open(path)` opens a persistent SQLite store. `add(text, vector, metadata, id)` stores a supplied numeric embedding and JSON metadata; `remove(id)` deletes it; `search(vector, limit)` returns matching text, metadata and cosine score; `close()` closes the connection.

Search currently scans stored vectors exactly and computes cosine similarity in process. There is no ANN index, embedding model, multi-process connection pool, or hosted vector service. Use an embedding model from `std.ai` to create the vectors before storing them.
