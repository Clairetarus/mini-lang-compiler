# src/minilang.py
# THE MAIN PROGRAM: runs one Mini-lang file through every compiler phase
# and prints what each phase produces.
#
# Usage:   python3 src/minilang.py tests/test4.mini          (show all phases)
#          python3 src/minilang.py tests/test4.mini --run    (also build and run it)

import os
import subprocess
import sys

from lexer import tokenize
from parser import parse_source, show_tree
from semantic import analyze
from tac import generate_tac, format_instruction
from optimizer import optimize
from codegen import CodeGenerator


def banner(title):
    print("\n" + "=" * 10 + " " + title + " " + "=" * 10)


def stop_with(errors):
    """Print the errors and stop: a program with errors cannot be compiled."""
    banner("COMPILATION STOPPED: ERRORS FOUND")
    for e in errors:
        print(e)
    sys.exit(1)


def main():
    path = sys.argv[1]
    with open(path) as f:
        source = f.read()

    banner("SOURCE CODE")
    print(source)

    banner("PHASE 1: LEXICAL ANALYSIS (tokens)")
    tokens, errors = tokenize(source)
    for token in tokens:
        print(token)
    if errors:
        stop_with(errors)

    banner("PHASE 2: SYNTAX ANALYSIS (syntax tree)")
    tree, errors = parse_source(source)
    if errors:
        stop_with(errors)
    show_tree(tree)

    banner("PHASE 3: SEMANTIC ANALYSIS (symbol table)")
    tree, symbols, errors = analyze(source)
    if errors:
        stop_with(errors)
    print("No errors. Variables found:")
    for name, var_type in symbols.items():
        print(f"  {name}: {var_type}")

    banner("PHASE 4: INTERMEDIATE CODE (three-address code)")
    code, types, errors = generate_tac(source)
    for instruction in code:
        print(format_instruction(instruction))

    banner("PHASE 5: OPTIMIZATION")
    optimized, stats = optimize(code, types)
    print("--- before ---")
    for instruction in code:
        print(format_instruction(instruction))
    print("--- after ---")
    for instruction in optimized:
        print(format_instruction(instruction))
    print(f"\nInstructions: {len(code)} -> {len(optimized)}")
    print(f"  Constant folding:          {stats['folded']}")
    print(f"  Algebraic simplification:  {stats['simplified']}")
    print(f"  Copy/constant propagation: {stats['propagated']}")
    print(f"  Dead code removed:         {stats['removed']}")

    banner("PHASE 6: ASSEMBLY CODE (NASM)")
    asm = CodeGenerator(optimized, types).generate()
    name = os.path.splitext(os.path.basename(path))[0]
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
    os.makedirs(folder, exist_ok=True)
    asm_path = os.path.join(folder, name + ".asm")
    with open(asm_path, "w") as f:
        f.write(asm)
    print(asm)
    print(f"(saved to output/{name}.asm)")

    if "--run" in sys.argv:
        banner("ASSEMBLE, LINK AND RUN")
        obj_path = os.path.join(folder, name + ".o")
        exe_path = os.path.join(folder, name + ".out")
        subprocess.run(["nasm", "-f", "elf64", asm_path, "-o", obj_path], check=True)
        subprocess.run(["gcc", "-no-pie", obj_path, "-o", exe_path], check=True)
        print("Program output:")
        sys.stdout.flush()
        subprocess.run([exe_path])


if __name__ == "__main__":
    main()
