#!/bin/sh
# Build the .deb in a clean Debian 12 container, install it and check that it works:
# docker run --rm -v "$PWD:/app" -w /app python:3.11-bookworm packaging/build_and_check_deb.sh
set -eu

apt-get update -q
apt-get install -yq libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0 libdbus-1-3 libfontconfig1
pip install -q ".[desktop]" pyinstaller
packaging/build_deb.sh

apt-get install -yq ./dist/*.deb
python3 packaging/check_app.py cato-rag
