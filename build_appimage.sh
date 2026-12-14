#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BUILD_DIR="$ROOT_DIR/build"
APPDIR="$BUILD_DIR/AppDir"
VENV_DIR="$BUILD_DIR/venv"
DIST_DIR="$ROOT_DIR/dist"
APPIMAGE_TOOL="$BUILD_DIR/appimagetool"

if [[ $(uname -m) != x86_64 ]]; then
    echo "This build script currently supports x86_64 Linux only." >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 is required to build Sony Companion." >&2
    exit 1
fi

for tool in desktop-file-validate magick; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "$tool is required to build Sony Companion." >&2
        exit 1
    fi
done

mkdir -p "$BUILD_DIR" "$DIST_DIR"
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/python" -m pip install -r "$ROOT_DIR/requirements.txt" pyinstaller

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/applications" \
    "$APPDIR/usr/share/sony-companion"

rm -rf "$BUILD_DIR/sony-companion" "$BUILD_DIR/pyinstaller"
"$VENV_DIR/bin/python" -m PyInstaller \
    --noconfirm \
    --clean \
    --onedir \
    --name sony-companion \
    --distpath "$BUILD_DIR" \
    --workpath "$BUILD_DIR/pyinstaller" \
    --specpath "$BUILD_DIR" \
    --paths "$ROOT_DIR/src" \
    --collect-all customtkinter \
    --collect-all numpy \
    --add-data "$ROOT_DIR/src/web:web" \
    "$ROOT_DIR/src/main.py"

cp -a "$BUILD_DIR/sony-companion/." "$APPDIR/usr/bin/"
for library in "$APPDIR/usr/bin/_internal/libvlc.so"* \
    "$APPDIR/usr/bin/_internal/libvlccore.so"*; do
    if [[ -e "$library" ]]; then
        rm "$library"
    fi
done
cp "$ROOT_DIR/packaging/AppRun" "$APPDIR/AppRun"
cp "$ROOT_DIR/packaging/sony-companion.desktop" "$APPDIR/sony-companion.desktop"
magick -background none "$ROOT_DIR/packaging/sony-companion.svg" \
    -resize 256x256 "$APPDIR/sony-companion.png"
cp "$ROOT_DIR/packaging/sony-companion-settings.json" \
    "$APPDIR/usr/share/sony-companion/settings.json"
chmod +x "$APPDIR/AppRun"
ln -sf usr/bin/sony-companion "$APPDIR/sony-companion"
cp "$ROOT_DIR/packaging/sony-companion.desktop" \
    "$APPDIR/usr/share/applications/sony-companion.desktop"

desktop-file-validate "$APPDIR/sony-companion.desktop"

if ! command -v appimagetool >/dev/null 2>&1; then
    if ! command -v curl >/dev/null 2>&1; then
        echo "curl is required to download appimagetool." >&2
        exit 1
    fi
    if [[ ! -x "$APPIMAGE_TOOL" ]]; then
        curl --fail --location --silent --show-error \
            "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage" \
            --output "$APPIMAGE_TOOL"
        chmod +x "$APPIMAGE_TOOL"
    fi
else
    APPIMAGE_TOOL=$(command -v appimagetool)
fi

OUTPUT="$DIST_DIR/Sony-companion-x86_64.AppImage"
ARCH=x86_64 "$APPIMAGE_TOOL" --no-appstream "$APPDIR" "$OUTPUT"
chmod +x "$OUTPUT"
echo "Built $OUTPUT"
