#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
OUTPUT_PATH="${1:-$PROJECT_ROOT/dist/MARKET_PILOT_SIMULATOR.zip}"
python "$SCRIPT_DIR/build_zip.py" --output "$OUTPUT_PATH"
