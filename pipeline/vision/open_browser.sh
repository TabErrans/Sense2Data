#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
set -eu
if command -v firefox >/dev/null 2>&1; then
  exec firefox --new-tab "$1"
fi
for browser in google-chrome google-chrome-stable chromium chromium-browser; do
  if command -v "$browser" >/dev/null 2>&1; then
    exec "$browser" "$1"
  fi
done
echo "No supported browser found. Open the location printed above manually." >&2
