#!/bin/bash
set -eu
cd "$(dirname "$0")"
cmake -S llvm-project/llvm -B build-rustllvm -DLLVM_ENABLE_PROJECTS=clang
ninja -C build-rustllvm -j10 clang clang-resource-headers
ln -sf clang build-rustllvm/bin/clang++
