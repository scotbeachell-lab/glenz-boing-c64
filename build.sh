#!/bin/sh
# needs python3 (numpy, pillow), acme; exomizer optional
set -e
cd "$(dirname "$0")"
python3 gen.py
acme -l build/labels.txt boing.asm
if command -v exomizer >/dev/null; then
  exomizer sfx basic -q -o boing-glenz.prg build/boing.prg
else cp build/boing.prg boing-glenz.prg; fi
ls -l boing-glenz.prg
