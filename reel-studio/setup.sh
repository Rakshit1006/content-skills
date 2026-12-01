#!/usr/bin/env bash
# One-time setup for reel-studio on Linux or macOS.
# Installs: ffmpeg, whisper.cpp (+ multilingual small model), HyperFrames CLI, OpenCV, numpy.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)

if ! command -v ffmpeg >/dev/null; then
  if command -v brew >/dev/null; then brew install ffmpeg; else sudo apt-get update && sudo apt-get install -y ffmpeg; fi
fi

if ! command -v whisper-cli >/dev/null; then
  if command -v brew >/dev/null; then brew install whisper-cpp
  else
    mkdir -p ~/Developer && cd ~/Developer
    [ -d whisper.cpp ] || git clone --depth 1 https://github.com/ggml-org/whisper.cpp
    cd whisper.cpp && cmake -B build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_TESTS=OFF && cmake --build build -j --config Release
    sudo ln -sf "$PWD/build/bin/whisper-cli" /usr/local/bin/whisper-cli
  fi
fi

mkdir -p ~/.cache/whisper
[ -f ~/.cache/whisper/ggml-small.bin ] || curl -L -o ~/.cache/whisper/ggml-small.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin

command -v hyperframes >/dev/null || npm install -g hyperframes   # needs Node 22.19+
hyperframes browser ensure || true

python3 -m pip install --user opencv-python-headless numpy 2>/dev/null \
  || python3 -m pip install --break-system-packages opencv-python-headless numpy

chmod +x "$HERE"/*.sh "$HERE"/*.py
echo "reel-studio ready. Link it as a skill:  ln -sfn $HERE ~/.claude/skills/reel-studio"
