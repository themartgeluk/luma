# std.vectors

Import with `import std.vectors`. The module stores text, numeric vectors and JSON metadata in a local SQLite database.

## Open a store

```luma
import std.vectors
let store = std.vectors.open("data/embeddings.sqlite")
```

The database path is resolved under the project root. The store creates its parent directory and a `vectors` table if needed.

## Store methods

| Method | Arguments | Description |
|---|---|---|
| `add(text, vector, metadata, identifier)` | 2–4 | Insert or replace a vector record; returns its ID |
| `remove(identifier)` | 1 | Delete by ID; returns whether a row was deleted |
| `search(vector, limit)` | 1–2 | Cosine-similarity search; limit defaults to 5 and must be 1–100 |
| `close()` | 0 | Close the SQLite connection |

The vector must contain at least one finite numeric value. Search ignores stored vectors whose dimensions differ from the query. Results are ordered by descending cosine similarity and contain `id`, `text`, `score` and `metadata`.

If no identifier is supplied, a UUID is generated. Adding an existing identifier replaces that record. Metadata defaults to an empty object.

```luma
import std.vectors
let store = std.vectors.open("data/embeddings.sqlite")
store.add("A note about LUMA", [0.1, 0.2, 0.3], {topic: "language"})
let results = store.search([0.1, 0.2, 0.25], 5)
say results
store.close()
```

The store is local SQLite persistence, not a hosted vector database. Close it when finished. Cosine similarity is not meaningful for zero-magnitude vectors; the implementation returns a score of zero in those cases.
