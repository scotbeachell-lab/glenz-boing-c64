#!/bin/sh
# Builds lunarjetman.crt and build/<part>.prg. Needs python3 (numpy, pillow), acme
set -e
cd "$(dirname "$0")/.."
python3 gen.py
exec python3 cart/pack.py "$@"
