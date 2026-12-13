#!/bin/sh
set -eu
DEST="/usr/local/lib/luma"
BIN="/usr/local/bin"
if [ "$(id -u)" -ne 0 ]; then
  echo "Run with administrator privileges: sudo /usr/local/lib/luma/uninstall.sh" >&2
  exit 1
fi
if [ -L "$DEST" ] || [ ! -f "$DEST/luma-install.json" ] || ! grep -Eq '"schema"[[:space:]]*:[[:space:]]*1' "$DEST/luma-install.json" || ! grep -Eq '"product"[[:space:]]*:[[:space:]]*"LUMA"' "$DEST/luma-install.json"; then
  echo "Refusing to remove a directory without a valid LUMA manifest: $DEST" >&2; exit 1
fi
for name in luma lpm; do
  link="$BIN/$name"
  if [ -L "$link" ]; then
    current=$(readlink "$link")
    case "$current" in "$DEST/$name") rm -f "$link" ;; *) echo "Leaving unrelated symlink untouched: $link -> $current" ;; esac
  fi
done
rm -rf "$DEST"
echo "LUMA uninstalled. User configuration and projects were preserved."
