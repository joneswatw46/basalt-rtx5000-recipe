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
base=e013a79b3a598630784c716f058a0db1185e9f2e
tree=2149ff3ae19093ab2390250a9f9eac4abbfd1fee
[[ ! -e "$src" ]] || { echo "Choose a new BASALT_DIR" >&2; exit 1; }
tag=v0.9.0
if [[ $PROFILE == edge || $PROFILE == wake10 || $PROFILE == upstream10 ]]; then
  tag=v0.10.0
  base=a4cfc94f798402d9895a55a68fdd3fafcc6ec429
fi
git clone --branch "$tag" --depth 1 https://github.com/jesdga95/basalt.git "$src"
cd "$src"
[[ $(git rev-parse HEAD) == "$base" ]]
if [[ $tag == v0.10.0 ]]; then
  [[ $(git write-tree) == 28f1509aabc223c16aaa2f9f22880976c8f5e2a5 ]]
  if [[ $PROFILE == edge ]]; then
    git apply --index "$here/edge-v0.10.0.patch"
    [[ $(git write-tree) == 348918bfb2cd0a626edaf4855be1a4e66fd179d8 ]]
  elif [[ $PROFILE == wake10 ]]; then
    git apply --index "$here/wake-v0.10.0.patch"
    [[ $(git write-tree) == 1854fb97fb5962f6acece5f88cc048410af4141d ]]
  fi
else
  git apply --check "$here/basalt-v0.9.0.patch"
  git apply --index "$here/basalt-v0.9.0.patch"
  [[ $(git write-tree) == "$tree" ]]
  if [[ $PROFILE == interleave ]]; then
    git apply --index "$here/interleave.patch"
    [[ $(git write-tree) == 1ebd07fe9ba31e0a79045e26d716c16ad59270f9 ]]
  elif [[ $PROFILE == adaptive || $PROFILE == wake ]]; then
    git apply --index "$here/adaptive.patch"
    [[ $(git write-tree) == 8ad360639b42186a8aff7b513c8cb47aaa042f06 ]]
    if [[ $PROFILE == wake ]]; then
      git apply --index "$here/wake.patch"
      [[ $(git write-tree) == 23d7628c6face919b73fb3e5a8db2822f67d2b54 ]]
    fi
  fi
fi
uv sync --frozen
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CUDA_ARCHITECTURES=120 -DBASALT_MODELS=mistral5 \
  -DBUILD_TESTING=OFF -DBASALT_PYTHON_ENV=OFF
cmake --build build --parallel "${JOBS:-4}" --target basalt
bin/basalt --version
if [[ $PROFILE != upstream10 ]]; then
  .venv/bin/python -B -m unittest serve.tests.test_mistral5_agent_checks
fi
