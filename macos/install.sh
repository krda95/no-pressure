#!/bin/sh
# Builds "No Pressure.app" for this copy of the project. Usage: ./macos/install.sh [target folder]
set -eu
[ "$(uname -s)" = Darwin ] || { echo 'Ten skrypt działa tylko na macOS.' >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
project=$(dirname "$here")
target=${1:-"$HOME/Desktop"}
app="$target/No Pressure.app"
id=pl.no-pressure.launcher

if [ -e "$app" ] && [ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Contents/Info.plist" 2>/dev/null)" != "$id" ]; then
    echo "W tym miejscu jest już inna aplikacja: $app" >&2
    exit 1
fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
build="$work/No Pressure.app"
osacompile -s -o "$build" "$here/app.applescript"
printf '%s' "$project" >"$build/Contents/Resources/project-path"
cp "$here/icon.icns" "$build/Contents/Resources/applet.icns"
rm -f "$build/Contents/Resources/Assets.car"

plist="$build/Contents/Info.plist"
set_key() { /usr/libexec/PlistBuddy -c "Delete :$1" "$plist" 2>/dev/null || true; /usr/libexec/PlistBuddy -c "Add :$1 string $2" "$plist"; }
/usr/libexec/PlistBuddy -c 'Delete :CFBundleIconName' "$plist" 2>/dev/null || true
set_key CFBundleIdentifier "$id"
set_key CFBundleName 'No Pressure'
set_key NSDocumentsFolderUsageDescription 'Tu jest folder z grą No Pressure.'
set_key NSDesktopFolderUsageDescription 'Tu jest folder z grą No Pressure.'
codesign --force --sign - "$build" 2>/dev/null

mkdir -p "$target"
rm -rf "$app"
ditto "$build" "$app"
echo "Gotowe: $app"
