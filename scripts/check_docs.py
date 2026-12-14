from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN_LINK = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")


def main() -> int:
    files = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
    errors: list[str] = []
    checked = 0
    for source in files:
        if not source.is_file():
            continue
        for raw in MARKDOWN_LINK.findall(source.read_text(encoding="utf-8")):
            target = raw.strip().split()[0].strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            path = unquote(parsed.path)
            resolved = (source.parent / path).resolve()
            try:
                resolved.relative_to(ROOT)
            except ValueError:
                errors.append(f"{source.relative_to(ROOT)}: link escapes repository: {target}")
                continue
            checked += 1
            if not resolved.exists():
                errors.append(f"{source.relative_to(ROOT)}: missing local target: {target}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"Checked {checked} local Markdown links across {len(files)} documentation files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
