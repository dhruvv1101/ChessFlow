#!/usr/bin/env bash
set -euo pipefail

APP_PATH="${1:-dist/ChessFlow.app}"
DMG_PATH="${2:-dist/ChessFlow.dmg}"
STAGING_DIR="dist/dmg-staging"

if [ ! -d "$APP_PATH" ]; then
  echo "App bundle not found at $APP_PATH"
  exit 1
fi

rm -rf "$STAGING_DIR"
mkdir -p "$STAGING_DIR"
cp -R "$APP_PATH" "$STAGING_DIR/"
ln -s /Applications "$STAGING_DIR/Applications"
rm -f "$DMG_PATH"

hdiutil create \
  -volname "ChessFlow" \
  -srcfolder "$STAGING_DIR" \
  -ov \
  -format UDZO \
  "$DMG_PATH"

echo "Created $DMG_PATH"
