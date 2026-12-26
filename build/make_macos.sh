#!/bin/zsh
# Assemble MASON.app (arm64) and a dmg. Run on macOS. Requires: cache/ downloads, build/macos-arm64/runtime/python prepared.
set -e
APP=$(cd "$(dirname "$0")/.." && pwd)
B=$APP/build/macos-arm64
V=$(sed -n 's/^version = "\(.*\)"/\1/p' "$APP/pyproject.toml")
test -n "$V"
mkdir -p $B/runtime $B/dist
# opencode binary
if [ ! -x $B/runtime/opencode ]; then
  tmp=$(mktemp -d); tar xzf $APP/cache/opencode-darwin-arm64-1.18.26.tgz -C $tmp
  cp $tmp/package/bin/opencode $B/runtime/opencode; chmod +x $B/runtime/opencode; rm -rf $tmp
fi
# bundle skeleton
BUNDLE=$B/dist/MASON.app; rm -rf $BUNDLE; mkdir -p $BUNDLE/Contents/MacOS $BUNDLE/Contents/Resources
R=$BUNDLE/Contents/Resources
cp -R $B/runtime $R/runtime
# Refresh MASON even when the cached Python runtime contains an earlier version.
P=$R/runtime/python
SP=$P/lib/python3.12/site-packages
wheel_dir=$(mktemp -d)
trap 'rm -rf "$wheel_dir"' EXIT
if [[ -n "$MASON_WHEEL" ]]; then
  wheel=$MASON_WHEEL
else
  "$P/bin/python3" -IB -m pip wheel --no-deps -w "$wheel_dir" "$APP"
  wheel=$wheel_dir/mason_mcp-$V-py3-none-any.whl
fi
"$P/bin/python3" -IB -m pip install --no-compile --no-deps --no-index --target "$wheel_dir/site" "$wheel"
rm -rf "$SP/mason_mcp" "$SP"/mason_mcp-*.dist-info(N)
mv "$wheel_dir/site/mason_mcp" "$wheel_dir/site/mason_mcp-$V.dist-info" "$SP/"
for command in mason-mcp mason-viewer; do
  entry=main
  if [[ $command == mason-viewer ]]; then entry=static_main; fi
  printf '%s\n' '#!/bin/sh' 'HERE="$(cd "$(dirname "$0")" && pwd)"' "exec \"\$HERE/python3\" -IB -c 'from mason_mcp.server import $entry; $entry()' \"\$@\"" > "$P/bin/$command"
  chmod +x "$P/bin/$command"
done
"$P/bin/python3" -IB -c 'import sys,mason_mcp; assert mason_mcp.__version__ == sys.argv[1]' "$V"
cp -R $APP/launcher $R/launcher; cp -R $APP/docs $R/docs; cp -R $APP/examples $R/examples
# the .app executable opens a Terminal window running the launcher (the setup wizard needs a terminal)
cat > $BUNDLE/Contents/MacOS/MASON <<'EOF'
#!/bin/zsh
DIR="$(cd "$(dirname "$0")/../Resources" && pwd)"
open -a Terminal "$DIR/MASON.command"
EOF
chmod +x $BUNDLE/Contents/MacOS/MASON
cat > $R/MASON.command <<'EOF'
#!/bin/zsh
DIR="$(cd "$(dirname "$0")" && pwd)"
export MASON_HOME="$DIR"
exec "$DIR/runtime/python/bin/python3" "$DIR/launcher/mason.py" "$@"
EOF
chmod +x $R/MASON.command
cat > $BUNDLE/Contents/Info.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>MASON</string><key>CFBundleDisplayName</key><string>MASON</string>
<key>CFBundleIdentifier</key><string>org.mason.desktop</string><key>CFBundleVersion</key><string>$V</string>
<key>CFBundleShortVersionString</key><string>$V</string><key>CFBundleExecutable</key><string>MASON</string>
<key>CFBundlePackageType</key><string>APPL</string><key>LSMinimumSystemVersion</key><string>12.0</string>
<key>CFBundleIconFile</key><string>MASON.icns</string>
</dict></plist>
EOF
[ -f $APP/build/MASON.icns ] && cp $APP/build/MASON.icns $R/MASON.icns
# clean-up of the python runtime inside the bundle (tests, caches)
find $R -name "__pycache__" -type d -prune -exec rm -rf {} + 2>/dev/null || true
# dmg
DMG=$B/dist/MASON-$V-macos-arm64.dmg; rm -f $DMG
stage=$(mktemp -d); cp -R $BUNDLE $stage/; ln -s /Applications $stage/Applications
hdiutil create -volname "MASON $V" -srcfolder $stage -ov -format UDZO -quiet $DMG; rm -rf $stage
du -sh $BUNDLE $DMG
