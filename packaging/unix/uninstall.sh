#!/bin/sh
set -eu
if [ "${1:-}" != "--confirmed" ]; then
  printf 'Type UNINSTALL LUMA to remove this application directory: '
  IFS= read -r answer
  if [ "$answer" != "UNINSTALL LUMA" ]; then
    echo "Uninstall cancelled."
    exit 1
  fi
fi
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BIN_DIR="$HOME/.local/bin"
[ ! -f "$ROOT/share/luma/bin-directory.txt" ] || BIN_DIR=$(cat "$ROOT/share/luma/bin-directory.txt")
for LINK in "$BIN_DIR/luma" "$BIN_DIR/lpm"; do
 if [ -L "$LINK" ]; then
  TARGET=$(readlink "$LINK")
  case "$TARGET" in "$ROOT/luma"|"$ROOT"/*) rm -f -- "$LINK" ;; esac
 fi
done
cd "$HOME"
sleep 2
rm -rf -- "$ROOT"
echo "LUMA application files removed. User configuration and project files were preserved."
