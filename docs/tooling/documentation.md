# API Documentation

Add documentation comments immediately above functions:

```luma
/// Greets a person by name.
function greet(name)
    return "Hello, {name}!"
end
```

Generate HTML with `luma docs . --output docs/api`. Open `docs/api/index.html`. The generator extracts function signatures and adjacent `///` comments from project source. The same comments are exposed in LSP hover/signature help for symbols in the open file.