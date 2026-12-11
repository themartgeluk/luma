#!/bin/sh
set -eu

PACKAGE_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
DEST_INPUT=\${LUMA_INSTALL_DIR:-"$HOME/.local/opt/luma"}
BIN_INPUT=\${LUMA_BIN_DIR:-"$HOME/.local/bin"}

case "$DEST_INPUT" in
  /*) DEST_PARENT=$(dirname -- "$DEST_INPUT"); DEST_NAME=$(basename -- "$DEST_INPUT") ;;
  *) DEST_PARENT=$(dirname -- "$(pwd)/$DEST_INPUT"); DEST_NAME=$(basename -- "$DEST_INPUT") ;;
esac
[ "$DEST_NAME" != "." ] && [ "$DEST_NAME" != ".." ] && [ -n "$DEST_NAME" ] || {
  echo "Invalid LUMA installation directory: $DEST_INPUT" >&2
  exit 1
}
mkdir -p "$DEST_PARENT"
DEST_PARENT=$(CDPATH= cd -- "$DEST_PARENT" && pwd -P)
DEST="$DEST_PARENT/$DEST_NAME"

mkdir -p "$BIN_INPUT"
BIN_DIR=$(CDPATH= cd -- "$BIN_INPUT" && pwd -P)
LINK="$BIN_DIR/luma"
LPM_LINK="$BIN_DIR/lpm"
AUTO_CONFIRM=0
case "${1:-}" in
  "") ;;
  --yes)
    [ "$#" -eq 1 ] || { echo "Usage: sh install.sh [--yes|--help]" >&2; exit 2; }
    AUTO_CONFIRM=1
    ;;
  --help|-h)
    echo "Usage: sh install.sh [--yes]"
    echo "Install LUMA for the current user; --yes skips the confirmation prompt."
    exit 0
    ;;
  *)
    echo "Unknown installer option: $1" >&2
    echo "Usage: sh install.sh [--yes|--help]" >&2
    exit 2
    ;;
esac
STAGE="$DEST.stage.$$"
BACKUP="$DEST.backup.$$"
LUMA_LINK_STAGE="$BIN_DIR/.luma-link-$$"
LPM_LINK_STAGE="$BIN_DIR/.lpm-link-$$"
ACTIVATED=0
COMMITTED=0
OLD_LUMA_LINK=
OLD_LPM_LINK=

case "$DEST" in
  "$PACKAGE_DIR"|"$PACKAGE_DIR"/*) echo "Install outside the extracted package directory." >&2; exit 1 ;;
esac
if [ -L "$DEST" ]; then
  echo "Refusing to install through a symbolic-link destination: $DEST" >&2
  exit 1
fi

for candidate in "$LINK" "$LPM_LINK"; do
  if [ -e "$candidate" ] && [ ! -L "$candidate" ]; then
    echo "Refusing to replace unrelated file: $candidate" >&2
    exit 1
  fi
  if [ -L "$candidate" ]; then
    CURRENT=$(readlink "$candidate")
    case "$CURRENT" in
      "$DEST/luma"|"$DEST/lpm"|"$DEST"/*) ;;
      *) echo "Refusing to replace unrelated symlink: $candidate" >&2; exit 1 ;;
    esac
  fi
done
[ ! -L "$LINK" ] || OLD_LUMA_LINK=$(readlink "$LINK")
[ ! -L "$LPM_LINK" ] || OLD_LPM_LINK=$(readlink "$LPM_LINK")

if [ -e "$DEST" ]; then
  if [ ! -f "$DEST/luma-install.json" ] ||
     ! grep -Eq '"schema"[[:space:]]*:[[:space:]]*1' "$DEST/luma-install.json" ||
     ! grep -Eq '"product"[[:space:]]*:[[:space:]]*"LUMA"' "$DEST/luma-install.json"; then
    echo "Refusing to overwrite an unmanaged or invalid installation directory: $DEST" >&2
    exit 1
  fi
  if [ ! -x "$DEST/luma" ]; then
    echo "Existing LUMA installation is missing its executable: $DEST/luma" >&2
    exit 1
  fi
fi

if [ "\${1:-}" != "--yes" ]; then
  printf 'Install or upgrade LUMA into %s? [y/N] ' "$DEST"
  IFS= read -r answer
  case "$answer" in y|Y|yes|YES) ;; *) echo "Cancelled."; exit 1 ;; esac
fi

[ ! -e "$STAGE" ] && [ ! -e "$BACKUP" ] || {
  echo "A staging or backup path already exists; refusing to overwrite it." >&2
  exit 1
}

cleanup() {
  status=$?
  trap - 0 HUP INT TERM
  rm -rf -- "$STAGE" "$LUMA_LINK_STAGE" "$LPM_LINK_STAGE" 2>/dev/null || true
  if [ "$COMMITTED" -ne 1 ] && [ "$ACTIVATED" -eq 1 ]; then
    echo "Installation did not complete; restoring the previous state." >&2
    rm -rf -- "$DEST" 2>/dev/null || true
    if [ -e "$BACKUP" ]; then mv -- "$BACKUP" "$DEST" || status=1; fi
    if [ -n "$OLD_LUMA_LINK" ]; then
      ln -s "$OLD_LUMA_LINK" "$LUMA_LINK_STAGE" && mv -f -- "$LUMA_LINK_STAGE" "$LINK" || status=1
    else
      rm -f -- "$LINK"
    fi
    if [ -n "$OLD_LPM_LINK" ]; then
      ln -s "$OLD_LPM_LINK" "$LPM_LINK_STAGE" && mv -f -- "$LPM_LINK_STAGE" "$LPM_LINK" || status=1
    else
      rm -f -- "$LPM_LINK"
    fi
  fi
  exit "$status"
}
trap cleanup 0
trap 'exit 1' HUP INT TERM

mkdir "$STAGE"
cp -R "$PACKAGE_DIR/." "$STAGE/"
"$STAGE/luma" setup --check

if [ -e "$DEST" ]; then mv -- "$DEST" "$BACKUP"; fi
if ! mv -- "$STAGE" "$DEST"; then
  [ ! -e "$BACKUP" ] || mv -- "$BACKUP" "$DEST"
  echo "Activation failed." >&2
  exit 1
fi
ACTIVATED=1

if ! "$DEST/luma" version; then
  echo "New LUMA installation failed its startup check." >&2
  exit 1
fi

ln -s "$DEST/luma" "$LUMA_LINK_STAGE"
ln -s "$DEST/lpm" "$LPM_LINK_STAGE"
mv -f -- "$LUMA_LINK_STAGE" "$LINK"
mv -f -- "$LPM_LINK_STAGE" "$LPM_LINK"
mkdir -p "$DEST/share/luma"
printf '%s\n' "$BIN_DIR" > "$DEST/share/luma/bin-directory.txt"

COMMITTED=1
trap - 0 HUP INT TERM

if [ -e "$BACKUP" ]; then
  echo "Previous installation preserved for rollback at $BACKUP"
fi
echo "LUMA installed at $DEST"
echo "Executable link: $LINK"
case ":\${PATH:-}:" in
  *":$BIN_DIR:"*) echo "PATH already contains $BIN_DIR." ;;
  *) echo "Add to your shell profile: export PATH=\"$BIN_DIR:\\$PATH\"" ;;
esac

VSIX=$(find "$DEST/share/luma/vscode" -maxdepth 1 -name '*.vsix' -print -quit 2>/dev/null || true)
if [ -n "$VSIX" ] && command -v code >/dev/null 2>&1 && [ "\${LUMA_SKIP_VSCODE:-0}" != "1" ]; then
  if [ "\${LUMA_INSTALL_VSCODE:-0}" = "1" ]; then
    code --install-extension "$VSIX" || echo "Warning: VS Code extension installation failed." >&2
  elif [ -t 0 ]; then
    printf 'Install the bundled LUMA VS Code extension? [y/N] '
    IFS= read -r answer || answer=
    case "$answer" in
      y|Y|yes|YES) code --install-extension "$VSIX" || echo "Warning: VS Code extension installation failed." >&2 ;;
    esac
  fi
fi
