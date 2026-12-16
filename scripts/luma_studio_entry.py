#!/usr/bin/env python3
"""PyInstaller entry point for the standalone LUMA Studio desktop app."""
from luma.studio import main

if __name__ == "__main__":
    raise SystemExit(main())
