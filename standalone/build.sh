#!/bin/bash
# Preview 6 uses the same interactive profile measured on Leopard.
set -eu
cd "$(dirname "$0")/.."
bash bench/build.sh interactive
mkdir -p logs stage
cp target/bench/logs/interactive logs/last-cli
