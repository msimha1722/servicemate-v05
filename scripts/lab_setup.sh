#!/usr/bin/env bash
# Run once in every new Prayogshala session (the pod is wiped when a session ends).
#   bash scripts/lab_setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL="${SERVICEMATE_MODEL:-llama3.1:8b}"
URL="http://127.0.0.1:11434/api/version"
SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi

if ! command -v ollama >/dev/null; then
  if command -v apt-get >/dev/null; then
    $SUDO apt-get update -qq
    $SUDO apt-get install -y -qq curl zstd pciutils lshw
  fi
  curl -fsSL https://ollama.com/install.sh | sh
fi

if ! curl -sf "$URL" >/dev/null; then
  nohup ollama serve > /tmp/ollama.log 2>&1 &
  for _ in $(seq 60); do
    curl -sf "$URL" >/dev/null && break
    sleep 1
  done
fi

ollama pull "$MODEL"
python -m unittest discover -s tests -t .
nvidia-smi
ollama list
echo
echo "Ready. Start the chat with:"
echo "  python main.py --user C001 --date 2026-12-05 --reset --show-steps"
