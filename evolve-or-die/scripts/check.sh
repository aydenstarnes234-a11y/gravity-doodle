#!/usr/bin/env bash
# Runs unit tests, builds the place, and type-checks every script against the Roblox API.
# Tool locations can be overridden: LUAU, ROJO, LUAU_LSP, ROBLOX_DEFS.
set -euo pipefail
cd "$(dirname "$0")/.."

LUAU=${LUAU:-luau}
ROJO=${ROJO:-rojo}
LUAU_LSP=${LUAU_LSP:-luau-lsp}
ROBLOX_DEFS=${ROBLOX_DEFS:-globalTypes.d.luau}

echo "== unit tests"
"$LUAU" tests/run.luau

echo "== rojo build"
mkdir -p build
"$ROJO" build -o build/EvolveOrDie.rbxlx

echo "== type check"
"$ROJO" sourcemap -o sourcemap.json
"$LUAU_LSP" analyze --platform=roblox --sourcemap=sourcemap.json --definitions="$ROBLOX_DEFS" src
echo "all checks passed"
