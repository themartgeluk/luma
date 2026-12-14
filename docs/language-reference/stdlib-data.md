# std.data

Import with `import std.data`. This module reads/writes CSV files and constructs in-memory table objects.

## Module functions

| Function | Arguments | Description |
|---|---|---|
| `read_csv(path)` | 1 | Read a UTF-8-with-BOM-compatible CSV file into a Table |
| `write_csv(table_or_rows, path)` | 2 | Write a list of row objects or Table to CSV; returns row count |
| `table(rows)` | 1 | Construct a Table from a list of objects |

Paths are resolved under the project root. CSV headers become object keys. CSV values are initially strings; convert numeric columns explicitly before numeric analysis.

## Table properties and methods

| Member | Arguments | Description |
|---|---|---|
| `rows` | property | Copy of row objects |
| `columns` | property | Column names in first-seen order |
| `where(predicate)` | 1 | Filter rows using a LUMA callback |
| `sort_by(column, descending)` | 1 or 2 | Sort by column; descending defaults false |
| `sum(column)` | 1 | Sum non-empty values after numeric conversion |
| `average(column)` | 1 | Mean or nil for no numeric values |
| `median(column)` | 1 | Median or nil for no numeric values |
| `drop_missing(columns)` | 0 or 1 | Keep rows with values in all selected columns |
| `fill_missing(value, columns)` | 1 or 2 | Return rows with missing values replaced |
| `count()` | 0 | Row count |
| `group_by(column)` | 1 | Object mapping stringified values to Tables |

Missing means nil or the empty string. `sum`, `average` and `median` convert included values to floating-point numbers. Sorting places missing values after ordinary values in ascending order. Group keys are converted to strings.

```luma
import std.data
let table = std.data.read_csv("data/sales.csv")
let complete = table.drop_missing(["amount"])
say complete.count()
say complete.sum("amount")
let by_region = complete.group_by("region")
```
