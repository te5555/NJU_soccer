#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

python3 -m pip install -r requirements-build.txt
python3 scripts/build_release.py macos --mac-arch "${MAC_ARCH:-universal2}"

echo
echo "macOS app created in release/macos"
