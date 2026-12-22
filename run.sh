#!/bin/bash
# Usage: ./run.sh tests/test3.mini
# Compile Mini-lang -> assembly -> program, then run it.
set -e
python3 src/codegen.py "$1"
name=$(basename "$1" .mini)
nasm -f elf64 output/$name.asm -o output/$name.o
gcc -no-pie output/$name.o -o output/$name.out
./output/$name.out
