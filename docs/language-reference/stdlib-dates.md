# std.dates

Import with `import std.dates`.

| Function | Arguments | Description |
|---|---|---|
| `now()` | 0 | Current local date/time as ISO 8601 text with timezone |
| `today()` | 0 | Current local calendar date as ISO date text |
| `timestamp()` | 0 | Current UTC Unix timestamp in seconds |
| `format(timestamp, pattern)` | 1 or 2 | Format a Unix timestamp using strftime; default pattern `%Y-%m-%d %H:%M:%S` |
| `parse(text, pattern)` | 1 or 2 | Parse text using strptime; default pattern `%Y-%m-%d`; return Unix seconds |
| `add_days(iso_text, days)` | 2 | Add a number of days to ISO date/datetime text and return ISO text |

Formatting patterns use Python `strftime`/`strptime` directives. `format` uses the host machine's local timezone. `timestamp` is UTC-based.

```luma
import std.dates
let today = std.dates.today()
let stamp = std.dates.timestamp()
say today
say std.dates.format(stamp)
say std.dates.add_days(today, 7)
```
