#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
src=${BASALT_DIR:-"$here/basalt"}
base=e013a79b3a598630784c716f058a0db1185e9f2e
tree=2149ff3ae19093ab2390250a9f9eac4abbfd1fee
[[ ! -e "$src" ]] || { echo "Choose a new BASALT_DIR" >&2; exit 1; }
git clone --branch v0.9.0 --depth 1 https://github.com/jesdga95/basalt.git "$src"
cd "$src"
[[ $(git rev-parse HEAD) == "$base" ]]
git apply --check "$here/basalt-v0.9.0.patch"
git apply --index "$here/basalt-v0.9.0.patch"
[[ $(git write-tree) == "$tree" ]]
uv sync --frozen
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CUDA_ARCHITECTURES=120 -DBASALT_MODELS=mistral5 \
  -DBUILD_TESTING=OFF -DBASALT_PYTHON_ENV=OFF
cmake --build build --parallel "${JOBS:-4}" --target basalt
bin/basalt --version
.venv/bin/python -B -m unittest serve.tests.test_mistral5_agent_checks
