#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
case "${PROFILE:-baseline}" in
  baseline) default_dir="$here/basalt" ;;
  interleave) default_dir="$here/basalt-interleave" ;;
  adaptive) default_dir="$here/basalt-adaptive" ;;
  wake) default_dir="$here/basalt-wake" ;;
  *) echo "PROFILE must be baseline, interleave, adaptive or wake" >&2; exit 2 ;;
esac
src=${BASALT_DIR:-"$default_dir"}
base=e013a79b3a598630784c716f058a0db1185e9f2e
tree=2149ff3ae19093ab2390250a9f9eac4abbfd1fee
[[ ! -e "$src" ]] || { echo "Choose a new BASALT_DIR" >&2; exit 1; }
git clone --branch v0.9.0 --depth 1 https://github.com/jesdga95/basalt.git "$src"
cd "$src"
[[ $(git rev-parse HEAD) == "$base" ]]
git apply --check "$here/basalt-v0.9.0.patch"
git apply --index "$here/basalt-v0.9.0.patch"
[[ $(git write-tree) == "$tree" ]]
if [[ ${PROFILE:-baseline} == interleave ]]; then
  git apply --index "$here/interleave.patch"
  [[ $(git write-tree) == 1ebd07fe9ba31e0a79045e26d716c16ad59270f9 ]]
elif [[ ${PROFILE:-baseline} == adaptive || ${PROFILE:-baseline} == wake ]]; then
  git apply --index "$here/adaptive.patch"
  [[ $(git write-tree) == 8ad360639b42186a8aff7b513c8cb47aaa042f06 ]]
  if [[ $PROFILE == wake ]]; then
    git apply --index "$here/wake.patch"
    [[ $(git write-tree) == 23d7628c6face919b73fb3e5a8db2822f67d2b54 ]]
  fi
fi
uv sync --frozen
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CUDA_ARCHITECTURES=120 -DBASALT_MODELS=mistral5 \
  -DBUILD_TESTING=OFF -DBASALT_PYTHON_ENV=OFF
cmake --build build --parallel "${JOBS:-4}" --target basalt
bin/basalt --version
.venv/bin/python -B -m unittest serve.tests.test_mistral5_agent_checks
