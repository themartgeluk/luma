# Lexical structure

## Source files and statements

LUMA source files conventionally use the `.luma` extension. The lexer reads source from left to right and emits tokens with line, column and source-offset information.

Statements are separated by newline tokens. A semicolon is not a statement separator in the current lexer. Most compound statements begin with a keyword and end with `end`.

```luma
let first = 10
let second = 20
say first + second
```

Indentation is not used to determine block nesting. It is strongly recommended because it makes nested blocks readable.

## Whitespace and comments

Spaces, tabs and carriage returns separate tokens and are otherwise ignored. A line break is significant as a statement separator.

A comment begins with `#` or `///` and continues to the end of the line.

```luma
# This is a comment
/// This is also a line comment
let answer = 42 # trailing comment
```

There are no nested block comments in the current lexer.

## Identifiers and keywords

An identifier starts with a Unicode alphabetic character or underscore. Following characters may be alphabetic characters, digits or underscores. Names are case-sensitive.

Examples:

```luma
let user_name = "Ada"
let item2 = "pen"
let _internal = true
```

The following words are reserved by the lexer:

| Keyword | Purpose |
|---|---|
| `let`, `set`, `constant` | declarations and mutation |
| `say` | output statement |
| `if`, `otherwise`, `end` | conditional blocks and block termination |
| `function`, `return` | function declaration and return |
| `repeat`, `times`, `while`, `break`, `continue` | loops |
| `true`, `false`, `nil`, `null` | literal values |
| `and`, `or`, `not` | boolean operators |
| `import`, `from`, `as`, `export` | module operations |
| `struct`, `enum`, `match`, `case` | custom data and matching |
| `interface`, `implements` | interface contracts |
| `try`, `catch`, `finally`, `throw` | exception handling |

The word `type` is parsed as a type-alias declaration only when followed by an identifier. It is not listed as a lexer keyword.

## Number literals

The lexer supports decimal integer and decimal floating-point literals:

```luma
let count = 12
let ratio = 0.75
let negative = -8
```

A leading minus is a unary operator, not part of the numeric token. Exponent notation, hexadecimal notation, binary notation and numeric separators are not implemented by the current lexer.

## String literals

Single-quoted and double-quoted strings are supported. A quoted string cannot contain a literal newline; use triple quotes for multiline text.

```luma
let single = 'hello'
let double = "hello"
let multiline = """first line
second line"""
```

Supported escape behavior:

| Sequence | Result |
|---|---|
| `\\n` | newline |
| `\\t` | tab |
| `\\r` | carriage return |
| `\\0` | null character |
| `\\` followed by a newline | line continuation |
| backslash followed by another character | that character (the backslash is removed) |

A string token containing an opening curly brace is represented as an interpolated string expression. See [expressions](expressions.md).

## Literal values

| Literal | Runtime value | Type name |
|---|---|---|
| `true` | Boolean true | `boolean` |
| `false` | Boolean false | `boolean` |
| `nil` | null-like value | `null` |
| `null` | same value as `nil` | `null` |
| integer or decimal | numeric value | `number` |
| quoted text | string | `string` |

There is no separate integer and floating-point type in the static type vocabulary: both are `Number`.
