#!/bin/sh
set -eu
PACKAGE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEST=\${LUMA_INSTALL_DIR:-"$HOME/.local/opt/luma"}
BIN_DIR=\${LUMA_BIN_DIR:-"$HOME/.local/bin"}
case "$DEST" in /*) ;; *) DEST="$(pwd)/$DEST" ;; esac
case "$BIN_DIR" in /*) ;; *) BIN_DIR="$(pwd)/$BIN_DIR" ;; esac
LINK="$BIN_DIR/luma"
if [ -e "$LINK" ] && [ ! -L "$LINK" ]; then
  echo "Refusing to replace unrelated file: $LINK" >&2
  exit 1
fi
if [ -L "$LINK" ]; then
  CURRENT=$(readlink "$LINK")
  case "$CURRENT" in "$DEST/luma"|"$DEST"/*) ;; *) echo "Refusing to replace unrelated symlink: $LINK" >&2; exit 1 ;; esac
fi
case "$DEST" in "$PACKAGE_DIR"|"$PACKAGE_DIR"/*) echo "Install outside the extracted package directory." >&2; exit 1 ;; esac
if [ -e "$DEST" ]; then
 [ -f "$DEST/luma-install.json" ] && grep -q '"product": "LUMA"' "$DEST/luma-install.json" || { echo "Refusing to overwrite unmanaged directory: $DEST" >&2; exit 1; }
fi
if [ "\${1:-}" != "--yes" ]; then
 printf 'Install or upgrade LUMA into %s? [y/N] ' "$DEST"; read answer
 case "$answer" in y|Y|yes|YES) ;; *) echo "Cancelled."; exit 1 ;; esac
fi
PARENT=$(dirname -- "$DEST");STAGE="$DEST.stage.$$";BACKUP="$DEST.backup.$$"
mkdir -p "$PARENT";[ ! -e "$STAGE" ] || { echo "Staging path already exists." >&2; exit 1; }
mkdir "$STAGE"
cleanup(){ [ ! -e "$STAGE" ] || rm -rf -- "$STAGE"; }
trap cleanup EXIT HUP INT TERM
cp -R "$PACKAGE_DIR/." "$STAGE/"
"$STAGE/luma" setup --check
if [ -f "$STAGE/luma-install.json" ]; then
  EXPECTED=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["executable"]["sha256"])' "$STAGE/luma-install.json")
  ACTUAL=$(sha256sum "$STAGE/luma" 2>/dev/null | awk '{print $1}' || shasum -a 256 "$STAGE/luma" | awk '{print $1}')
  [ "$EXPECTED" = "$ACTUAL" ] || { echo "LUMA executable checksum mismatch." >&2; exit 1; }
fi
if [ -e "$DEST" ]; then mv "$DEST" "$BACKUP"; fi
if ! mv "$STAGE" "$DEST"; then [ ! -e "$BACKUP" ] || mv "$BACKUP" "$DEST"; echo "Activation failed." >&2; exit 1; fi
if ! "$DEST/luma" version; then rm -rf -- "$DEST"; [ ! -e "$BACKUP" ] || mv "$BACKUP" "$DEST"; echo "New install failed; previous version restored." >&2; exit 1; fi

mkdir -p "$BIN_DIR"
if [ -L "$LINK" ]; then rm -f -- "$LINK"; fi
ln -s "$DEST/luma" "$LINK"
mkdir -p "$DEST/share/luma";printf '%s\n' "$BIN_DIR" > "$DEST/share/luma/bin-directory.txt"
[ ! -e "$BACKUP" ] || echo "Previous installation preserved for rollback at $BACKUP"
echo "LUMA installed at $DEST";echo "Executable link: $LINK"
case ":\${PATH:-}:" in *":$BIN_DIR:"*) echo "PATH already contains $BIN_DIR." ;; *) echo "Add to your shell profile: export PATH=\"$BIN_DIR:\$PATH\"" ;; esac
if [ -n "$(find "$DEST/share/luma/vscode" -maxdepth 1 -name '*.vsix' -print -quit 2>/dev/null || true)" ] && command -v code >/dev/null 2>&1; then
 printf 'Install the bundled LUMA VS Code extension? [y/N] ';read answer
 case "$answer" in y|Y|yes|YES) code --install-extension "$DEST"/share/luma/vscode/*.vsix ;; esac
fi
trap - EXIT HUP INT TERM
