# Dependency management

LPM resolves dependency ranges against published registry versions and chooses the highest compatible stable semantic version. Supported requirements are exact versions, `*`, caret (`^1.2.3`), tilde (`~1.2.3`), and comparison operators (`>=1.2.3`, `<2.0.0`); comma-separated terms form an intersection.

Direct dependencies are stored in `[dependencies]`; development-only dependencies go in `[dev-dependencies]`. Both participate in installation and the lockfile. Package runtime dependencies are read from each package's `[dependencies]`.

LPM detects dependency cycles and incompatible requirements for a package already selected in the graph. It does not yet implement a general SAT/backtracking solver across every possible multi-version graph: a conflict is reported rather than silently selecting an incompatible version.

`luma.lock` stores exact versions, registry source, archive SHA-256, and dependency edges. Normal `lpm install` honors locked versions; `lpm update` deliberately ignores existing pins and re-resolves within manifest ranges. Installing with a matching archive in `.luma/cache` works offline. If the required archive is not cached, the registry must be reachable.

Uninstall removes the requested direct dependency, resolves the remaining graph, and prunes package versions no longer referenced by the project.
