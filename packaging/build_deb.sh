#!/bin/sh
# Build the .deb for this computer's architecture, in dist/.
# Run it on Debian 12: the result then works on Debian 12 and newer, and Ubuntu 24.04 and newer.
set -eu
cd "$(dirname "$0")/.."

version=$(python3 -c "import sys; sys.path.insert(0, 'src'); import cato_rag; print(cato_rag.__version__)")
architecture=$(dpkg --print-architecture)
root=build/deb

rm -rf "$root"
mkdir -p "$root/DEBIAN" "$root/opt" "$root/usr/bin" \
  "$root/usr/share/applications" "$root/usr/share/icons/hicolor/scalable/apps"

pyinstaller --noconfirm --windowed --name cato-rag --collect-data cato_rag \
  --collect-all chromadb src/cato_rag/__main__.py

cp -r dist/cato-rag "$root/opt/cato-rag"
ln -s /opt/cato-rag/cato-rag "$root/usr/bin/cato-rag"
cp packaging/cato-rag.desktop "$root/usr/share/applications/"
cp src/cato_rag/gui/icon.svg "$root/usr/share/icons/hicolor/scalable/apps/cato-rag.svg"

cat > "$root/DEBIAN/control" <<CONTROL
Package: cato-rag
Version: $version
Architecture: $architecture
Maintainer: cato-byte <188286963+cato-byte@users.noreply.github.com>
Depends: libc6 (>= 2.36), libegl1, libgl1, libxkbcommon-x11-0, libxcb-cursor0, libdbus-1-3, libfontconfig1
Section: science
Priority: optional
Description: Turn documents into vectors
 Embeds documents with BERT, Word2Vec, SVD or PCA, and stores the vectors
 in PostgreSQL with pgvector, Qdrant or Chroma.
CONTROL

dpkg-deb --build --root-owner-group "$root" "dist/cato-rag_${version}_${architecture}.deb"
