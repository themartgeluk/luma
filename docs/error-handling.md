# Structured error handling — design note

**Status: not implemented.** Current LUMA errors are reported as source-located exceptions by the interpreter and CLI.

A future structured model should separate programmer errors, expected operational failures and recoverable domain errors. It should preserve the original source location and a useful call trace when errors cross function boundaries.

Potential syntax:

    # Future syntax — not executable yet:
    try
        let result = read_file("data.json")
        say result
    catch error
        say "Something went wrong"
    finally
        say "Finished."
    end

Implementation requirements:
- A stable error value with a kind, message and optional structured data.
- Explicit throwing and catching semantics.
- Deterministic finally behavior on normal and exceptional exits.
- Clear propagation rules across functions and modules.
- Custom error types with typed catch compatibility.
- Stack traces that preserve LUMA source locations.
- Native runtime parity before claiming native support.

The current parser does not implement try, catch, finally or throw.
