#!/usr/bin/env bash
# Builds PyAV with an FFmpeg that only reads audio. README.md says why.
#
# Usage: build.sh FOLDER. The result is FOLDER/wheel/av-*.whl
# Runs in .github/workflows/pyav.yml. Needs MSYS2 with make, nasm and diffutils, uv,
# and the environment that Visual Studio's vcvars64.bat sets up.
set -euo pipefail

FFMPEG=9.1
FFMPEG_SHA256=1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433
PYAV=19.1.0
PYAV_SHA256=ad3b5d28670c1fe1ea8d4754f723ed9a05748fc882ff1af41455c9c76e6262b8
PYAV_URL=https://files.pythonhosted.org/packages/63/8f/2fde0455ca6da60fbb9a6f0e0d6b90f969ebd017207ffe83f4b5991513aa/av-$PYAV.tar.gz
# Raise this when the result changes but PyAV's version does not.
BUILD=1
# The build tools PyAV asks for are taken as they were on this day.
TOOLS_FROM=2026-12-26

mkdir -p "$1"
cd "$1"

fetch() { # URL SHA256 FILE
  curl -sSfL --retry 3 -o "$3" "$1"
  echo "$2 *$3" | sha256sum -c -
}
fetch "https://ffmpeg.org/releases/ffmpeg-$FFMPEG.tar.xz" "$FFMPEG_SHA256" "ffmpeg-$FFMPEG.tar.xz"
fetch "$PYAV_URL" "$PYAV_SHA256" "av-$PYAV.tar.gz"
tar -xf "ffmpeg-$FFMPEG.tar.xz"
tar -xf "av-$PYAV.tar.gz"

# FFmpeg: every container, every audio decoder of its own, and nothing else.
# Without --enable-gpl and without outside libraries it stays under the LGPL.
pushd "ffmpeg-$FFMPEG"
decoders=$(sed -n '\@^/\* audio codecs \*/@,\@^/\* subtitles \*/@s/.* ff_\(.*\)_decoder;.*/\1/p' libavcodec/allcodecs.c | paste -sd,)
./configure --toolchain=msvc --extra-cflags=-MD --prefix="$PWD/../ffmpeg" \
  --enable-shared --disable-static --disable-programs --disable-doc --disable-debug \
  --disable-autodetect --disable-network --disable-everything \
  --enable-protocol=file --enable-demuxers --enable-parsers \
  --enable-decoder="$decoders" --enable-filter=aformat,aresample
make -j"$(nproc)"
make install
popd

# PyAV: its own source, with FFmpeg's license added and a version that tells the two builds apart.
pushd "av-$PYAV"
sed -i "s/^__version__ = .*/__version__ = \"$PYAV+bocbang.$BUILD\"/" av/about.py
cp "../ffmpeg-$FFMPEG/COPYING.LGPLv2.1" FFMPEG-COPYING.LGPLv2.1
sed -i 's/^license-files = \[/&"FFMPEG-COPYING.LGPLv2.1", /' pyproject.toml
INCLUDE="$(cygpath -w ../ffmpeg/include);$INCLUDE" LIB="$(cygpath -w ../ffmpeg/bin);$LIB" \
  uv build --wheel --python 3.12 --exclude-newer "$TOOLS_FROM" --out-dir ../unrepaired
popd
uvx --exclude-newer "$TOOLS_FROM" delvewheel repair --no-mangle-all --add-path ffmpeg/bin -w wheel unrepaired/*.whl
