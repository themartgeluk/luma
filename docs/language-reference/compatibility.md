# Language feature compatibility

LUMA has an interpreter and a separate native compiler/VM. They do not currently implement identical language subsets. This page is intended to prevent an interpreter example from being mistaken for a feature that can be compiled to a standalone executable.

## Feature matrix

| Feature | Interpreter | Static checker | Native compiler/VM |
|---|---|---|---|
| Numbers, strings, Booleans, nil | Yes | Basic inference | Supported subset |
| Variables and constants | Yes | Annotated contracts | Supported subset |
| Arithmetic and comparisons | Yes | Basic inference | Supported subset |
| Lists and objects | Yes | Basic inference | Collections supported in ABI v2 |
| If/otherwise | Yes | Conditions checked conservatively | Supported subset |
| Repeat/while/break/continue | Yes | Basic control-flow checks | Supported subset varies by construct |
| User functions and recursion | Yes | Parameter/return contracts | Ordinary functions supported |
| Default parameters | Yes | Checked | Not supported |
| Named arguments | Yes for user functions | Checked | Rejected |
| Generic functions | Yes, supported inference subset | Yes | Rejected |
| Structs and methods | Yes | Yes | Rejected |
| Enums | Yes, payload-free | Yes | Rejected |
| Match | Yes, literal/enum/wildcard subset | Yes | Rejected |
| try/catch/finally/throw | Yes | Limited static analysis | Rejected |
| Type aliases | Compile-time | Yes | Erased |
| Interfaces | Compile-time conformance | Yes | Erased |
| Module imports | Yes | Imported values may be Any | Rejected |
| std.* modules | Interpreter-hosted | Conservative | Not available |
| async/await and task scheduler | No | No | No |

“Supported subset” means the native VM supports the language construct only where its bytecode and runtime implementation cover it. Consult the native backend guide and compiler diagnostics for exact restrictions.

## Static checking is not runtime type enforcement

The type checker validates contracts before CLI run/check/build and direct native compilation. It infers simple expressions and checks explicit annotations. Dynamic property access, imports and other values may become `Any`. This is not a full constraint solver and does not wrap every runtime value in a type object.

## Features that are not implemented

The current lexer/parser do not implement async/await syntax, task values, a scheduler, lambda/anonymous-function syntax, generator syntax, destructuring patterns, payload-carrying enum variants, generic structs, generic aliases, generic constraints/bounds, explicit generic call arguments or a full pattern-matching language.

Do not infer support from design notes or future-facing names in the repository. The parser and tests are the authority for what the language accepts today.

## Why the distinction exists

The interpreter executes the language AST directly. The native compiler lowers a subset into an intermediate representation and ABI v2 bytecode/runtime. A construct needs explicit lowering and runtime support before it can be used in a standalone native build. Unsupported constructs are intended to fail closed with diagnostics rather than silently compile incorrectly.
