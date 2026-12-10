# Asynchronous execution — design note

**Status: design only; no async/await execution exists.**

The current interpreter and native compiler are synchronous. A future async model must define scheduling and task semantics before async or await become accepted language features.

Potential syntax:

    # Future syntax — not executable yet:
    async function load_data()
        let response = await fetch("https://example.com/data")
        return response
    end

The design must specify:
- Whether async functions always return a task value.
- How tasks are scheduled and resumed.
- How I/O providers integrate without blocking the interpreter.
- Error propagation and cancellation.
- Task lifetime and shutdown behavior.
- Deterministic tests for races and cancellation.
- A native task ABI and a clear boundary for platform event loops.

The current language does not have async functions, await expressions, task values, a scheduler or asynchronous I/O integration. Tokens or roadmap references must not be interpreted as runtime support.
