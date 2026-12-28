#!/bin/bash
set -eu
cd "$(dirname "$0")/rustc-1.100.1-src"
python3 x.py build --stage 1 library --target aarch64-apple-darwin,powerpc-apple-darwin -j12
