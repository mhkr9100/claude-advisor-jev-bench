#!/usr/bin/env bash
# Builds the bench-sandbox:1 image used for every model tool call that runs code, and for graders.
set -euo pipefail
cd "$(dirname "$0")/.."
ctx=$(mktemp -d)
cp sandbox/Dockerfile "$ctx/"
pip download -q --only-binary=:all: --python-version 3.13 --platform manylinux_2_28_x86_64 \
  -d "$ctx/wheels" pandas==3.0.5 numpy==2.5.3 pytest==9.1.1
docker build -q -t bench-sandbox:1 "$ctx"
rm -rf "$ctx"
