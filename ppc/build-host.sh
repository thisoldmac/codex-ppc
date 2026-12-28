#!/bin/bash
set -eu
cd "$(dirname "$0")"
cd rustc-1.100.1-src
python3 x.py build --stage 1 compiler/rustc --target aarch64-apple-darwin -j 12
