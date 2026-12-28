#!/bin/bash
# DECODE setup for macOS. Run once, and again after a pull that changes packages:
#   scripts/macos/setup.sh
set -euo pipefail
cd "$(dirname "$0")/../.."

step() { printf '\n== %s\n' "$1"; }

step "Programs"
if ! command -v brew >/dev/null; then
    echo "Install Homebrew first: https://brew.sh" >&2
    exit 1
fi
command -v node >/dev/null || brew install node
command -v uv >/dev/null || brew install uv
command -v tailscale >/dev/null && command -v tailscaled >/dev/null || brew install tailscale
command -v turnserver >/dev/null || brew install coturn
if [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 24 ]; then
    echo "Node.js 24 or newer is needed; this is $(node -v)." >&2
    exit 1
fi

step "Meeting server"
(cd app/mirotalk && npm ci --no-audit --no-fund)
[ -f app/mirotalk/app/src/config.js ] || cp app/mirotalk/app/src/config.template.js app/mirotalk/app/src/config.js

step "Analysis environment"
uv sync --locked --project src/analysis --python 3.12

step "Gaze model (1.2 GB the first time)"
models=src/analysis/models
pilot=experiments/dec-115/models/kkrausse # older installations keep the same files here
if [ ! -f "$pilot/gaze-nc/xattn.fp32.onnx.data" ]; then
    uvx --from huggingface_hub hf download kkrausse/gaze-nc \
        model.json kv.fp32.onnx xattn.fp32.onnx xattn.fp32.onnx.data LICENSE.md --local-dir "$models/gaze-nc"
fi
if [ ! -f "$pilot/face_landmarker.task" ] && [ ! -f "$models/face_landmarker.task" ]; then
    mkdir -p "$models"
    # Under another name until it is complete: a broken download must not look like the model.
    curl -fL -o "$models/face_landmarker.part" \
        https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
    mv "$models/face_landmarker.part" "$models/face_landmarker.task"
fi

[ -d "/Applications/Google Chrome.app" ] || echo "Install Google Chrome: the PDF report needs it."
printf '\nReady. Start with: scripts/macos/run.sh\n'
