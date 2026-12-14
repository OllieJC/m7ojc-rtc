#!/bin/sh
# User-local installation for macOS 27 on Apple Silicon.
set -eu
test "$(uname -sm)" = 'Darwin arm64' || { echo 'Use native arm64 macOS.' >&2; exit 1; }
suite="$HOME/Applications/KiCad"
app="$suite/KiCad.app"
bin="$HOME/bin/kicad-cli"
config="$HOME/Library/Preferences/kicad/10.0"
name=kicad-unified-universal-10.0.9.dmg
sha=1d4ee0a26649559b257616255f1efbfbf4094ebd3fe493bb72cf7a5a6a8ec742

if [ ! -e "$suite" ]; then
    tmp=$(mktemp -d)
    trap 'if [ -d "$tmp/mount/KiCad" ]; then diskutil eject "$tmp/mount"; fi' EXIT
    curl -fLSs --retry 3 "https://kicad-downloads.s3.cern.ch/osx/stable/$name" -o "$tmp/$name"
    (cd "$tmp" && printf '%s  %s\n' "$sha" "$name" | shasum -a 256 -c -)
    diskutil image attach --readOnly --nobrowse --mountPoint "$tmp/mount" "$tmp/$name"
    mkdir -p "$HOME/Applications"
    ditto "$tmp/mount/KiCad" "$suite"
    diskutil eject "$tmp/mount"
    rm "$tmp/$name"
fi
codesign --verify --deep --strict "$app"
spctl --assess --type execute -vv "$app"
mkdir -p "$HOME/bin" "$config"
if [ ! -e "$bin" ] && [ ! -L "$bin" ]; then
    ln -s "$app/Contents/MacOS/kicad-cli" "$bin"
fi
test "$bin" -ef "$app/Contents/MacOS/kicad-cli" || { echo 'Check existing CLI path.' >&2; exit 1; }
for table in fp-lib-table sym-lib-table; do
    if [ ! -e "$config/$table" ]; then
        cp "$app/Contents/SharedSupport/template/$table" "$config/$table"
    fi
done
/usr/bin/arch -arm64 "$bin" version --format about
