# LUMA data science

`std.data.read_csv(path)` loads a CSV file into a table. CSV fields remain strings; use `number(value)` when doing numeric operations. Table properties `rows` and `columns` return copies. Table methods include `where(callback)`, `sort_by(column, descending)`, `sum(column)`, `average(column)`, `median(column)`, `count()`, `group_by(column)`, `drop_missing(columns)` and `fill_missing(value, columns)`. `std.data.write_csv(table_or_rows, path)` writes rows to a project-relative path.

Filtering callbacks are ordinary LUMA functions receiving a row object. File paths are resolved and checked against the project root before access.
