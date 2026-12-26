#!/bin/sh
# Install a portable MASON bundle on Linux. Keep the old installation on upgrade.
set -eu
die() { printf '%s\n' "$*" >&2; exit 1; }
SRC=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd)
test -x "$SRC/MASON" && test -x "$SRC/runtime/python/bin/python3" || die "Incomplete MASON bundle."
DEST=$(realpath -m -- "${1:-$HOME/.local/opt/MASON}")
case "$DEST" in
  /|"$HOME"|"$SRC"|"$SRC"/*) die "Choose a separate installation folder.";;
  *[![:print:]]*|*'%'*|*'"'*|*'$'*|*'\'*|*'`'*) die "Choose a simpler installation path.";;
esac
case "$SRC/" in "$DEST/"*) die "The installation folder cannot contain the source bundle.";; esac
case "$DEST" in
  "$HOME"/*) BIN="$HOME/.local/bin"; APPS="$HOME/.local/share/applications";;
  *) BIN="/usr/local/bin"; APPS="/usr/local/share/applications";;
esac
if [ -e "$DEST" ]; then
    [ -d "$DEST" ] || die "Destination is not a directory."
    if [ -n "$(ls -A -- "$DEST")" ]; then
        test -f "$DEST/launcher/mason.py" && test -x "$DEST/MASON" &&
        test -f "$DEST/uninstall.sh" || die "The destination contains other files. Choose an empty folder."
    fi
fi
mkdir -p -- "$(dirname -- "$DEST")" "$BIN" "$APPS"
STAGE=$(mktemp -d -- "$DEST.new.XXXXXXXX")
trap 'rm -rf -- "$STAGE"' EXIT
cp -R "$SRC"/. "$STAGE"/
chmod +x "$STAGE/MASON" "$STAGE/runtime/opencode" "$STAGE/runtime/python/bin/python3"
cat > "$STAGE/uninstall.sh" <<'UN'
#!/bin/sh
set -eu
DEST=$(CDPATH= cd -P -- "$(dirname -- "$0")" && pwd)
[ -f "$DEST/launcher/mason.py" ] && [ -x "$DEST/MASON" ] || exit 1
case "$DEST" in
  "$HOME"/*) BIN="$HOME/.local/bin"; APPS="$HOME/.local/share/applications";;
  *) BIN="/usr/local/bin"; APPS="/usr/local/share/applications";;
esac
if [ "$(readlink "$BIN/MASON" || true)" = "$DEST/MASON" ]; then
    rm -f -- "$BIN/MASON" "$APPS/mason.desktop"
fi
rm -rf -- "$DEST"
echo "MASON removed. Your configuration and workspace were kept."
UN
chmod +x "$STAGE/uninstall.sh"
if [ -d "$DEST" ]; then
    if ! rmdir -- "$DEST" 2>/dev/null; then
        OLD=$(mktemp -d -- "$DEST.previous.XXXXXXXX")
        mv -T -- "$DEST" "$OLD"
        echo "Previous installation saved in $OLD"
    fi
fi
mv -T -- "$STAGE" "$DEST"
trap - EXIT
ln -sfnT -- "$DEST/MASON" "$BIN/MASON"
cat > "$APPS/mason.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=MASON
Comment=Build atomistic structures using natural language
Exec="$DEST/MASON"
Terminal=true
Categories=Science;Education;
DESK
echo "Installed. Command: $BIN/MASON (make sure $BIN is on your PATH)"
echo "Uninstall: $DEST/uninstall.sh"
