#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
PROFILE=${PROFILE:-edge}
case "$PROFILE" in
  edge) default_dir="$here/basalt-edge" ;;
  baseline) default_dir="$here/basalt" ;;
  interleave) default_dir="$here/basalt-interleave" ;;
  adaptive) default_dir="$here/basalt-adaptive" ;;
  wake) default_dir="$here/basalt-wake" ;;
  upstream10) default_dir="$here/basalt-upstream10" ;;
  wake10) default_dir="$here/basalt-wake10" ;;
  *) echo "PROFILE must be edge, baseline, interleave, adaptive, wake, upstream10 or wake10" >&2; exit 2 ;;
esac
src=${BASALT_DIR:-"$default_dir"}
model=$(realpath -- "${MODEL:?Set MODEL to a .basalt file}")
key=$(realpath -- "${KEY_FILE:?Set KEY_FILE to a private API key file}")
[[ -s "$model" && -s "$key" ]] || { echo "Missing model or API key" >&2; exit 1; }
cd "$src"
export BASALT_MISTRAL5_AGENT_CHECKS=1 OPENBLAS_NUM_THREADS=1
extra=()
if [[ $PROFILE != upstream10 ]]; then
  extra+=(--kv-pool full)
fi
case "${1:-serve}" in
  plan) extra+=(--gpu-plan) ;;
  serve) ;;
  *) echo "Usage: start.sh [plan|serve]" >&2; exit 2 ;;
esac
exec "${BASALT_PYTHON:-.venv/bin/python}" -B -m serve.server \
  --engine-bin "$PWD/bin/basalt" --model "$model" --alias nemochonk \
  --host 127.0.0.1 --port "${PORT:-8080}" --api-key-file "$key" \
  --gpu 0 --kv fp8 --max-context "${CONTEXT:-262144}" \
  --vram-reserve-mib 4096 --max-running 6 --vision dynamic --spec 4 \
  --temperature 0 --thinking-temperature 0 "${extra[@]}"
