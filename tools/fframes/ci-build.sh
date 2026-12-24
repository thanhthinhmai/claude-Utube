#!/usr/bin/env bash
# specs/083 T012 (research R2, R4): build studio-ff for the Windows app on a Windows runner (Git Bash), with the LGPL
# FFmpeg pinned in bundle.lock, into dist/ff/win/: studio-ff.exe, the FFmpeg DLLs, the licences, ff-manifest.json.
# Needs on the runner: Rust (cargo), LLVM (libclang), python, curl. VERSION = the app version.
#   VERSION=0.4.0 bash tools/fframes/ci-build.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
OUT="$ROOT/dist/ff/win"
WORK="$ROOT/dist/ff/work"
VERSION="${VERSION:?set VERSION to the app version}"
PY="$(command -v python || command -v python3)"

lock() { "$PY" -c "import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])" "$HERE/bundle.lock" "$1"; }
NAME="$(lock name)"; URL="$(lock url)"; SHA="$(lock sha256)"

mkdir -p "$WORK" "$OUT"
ZIP="$WORK/$NAME.zip"
[ -f "$ZIP" ] || curl -fsSL -o "$ZIP" "$URL"
GOT="$(sha256sum "$ZIP" | cut -c1-64)"
[ "$GOT" = "$SHA" ] || { echo "FFmpeg download: sha256 $GOT, bundle.lock says $SHA" >&2; exit 1; }
[ -d "$WORK/$NAME" ] || "$PY" -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$ZIP" "$WORK"   # Git Bash has no unzip
FF="$WORK/$NAME"

win() { cygpath -w "$1"; }
LIBCLANG="${LIBCLANG_PATH:-C:\\Program Files\\LLVM\\bin}"
export FFMPEG_DIR="$(win "$FF")" LIBCLANG_PATH="$LIBCLANG"
export PATH="$FF/bin:$PATH"          # the proc-macro of fframes loads the FFmpeg DLLs while compiling (082 trap)
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$ROOT/dist/ff/target}"
cargo build --release --manifest-path "$HERE/Cargo.toml" --message-format short

rm -rf "$OUT"; mkdir -p "$OUT"
cp "$CARGO_TARGET_DIR/release/studio-ff.exe" "$OUT/"
DLLS="$("$PY" -c "import sys; sys.path.insert(0, sys.argv[1]); import ff; print(' '.join(ff.DLLS))" "$HERE")"
for d in $DLLS; do cp "$FF/bin/$d" "$OUT/"; done
cp "$FF/LICENSE.txt" "$OUT/LICENSE-ffmpeg.txt"
cat > "$OUT/LICENSE-fframes.txt" <<'EOF'
fframes 1.5.0 and fframes_skia_renderer 1.5.0 (https://github.com/dmtrkovalenko/fframes), MIT License,
Copyright (c) Dmitriy Kovalenko. Skia (BSD-3-Clause, Google), built by rust-skia. See CREDITS of claude-Utube.
EOF
"$PY" - "$HERE" "$OUT" "$VERSION" "$NAME" <<'EOF'
import hashlib, json, sys
from pathlib import Path
here, out, version, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
sys.path.insert(0, str(here))
import ff
files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir()) if p.is_file()}
lic = {"studio-ff.exe": "MIT", "LICENSE-ffmpeg.txt": "LGPL-3.0-or-later", "LICENSE-fframes.txt": "MIT",
       **{d: "LGPL-3.0-or-later" for d in ff.DLLS}}
m = {"version": version, "src_hash": ff.src_hash(), "fframes": ff.VERSION, "encoder": "nvenc", "ffmpeg": name,
     "licences": lic, "files": files}
(out / "ff-manifest.json").write_text(json.dumps(m, indent=1) + "\n")
print(json.dumps({k: m[k] for k in ("version", "src_hash", "ffmpeg")}))
EOF
ls -la "$OUT"
