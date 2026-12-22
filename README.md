# Mini-lang Compiler

A compiler for a small programming language called **Mini-lang**, written in Python.
It translates Mini-lang source code into x86-64 assembly (NASM) and runs it.

## The language

    int a = 5;            // declare and initialize
    float b;              // declare
    read(a);              // input
    b = 2.5 * a;          // assignment and arithmetic (+ - * /)
    if (a > 3) {          // conditions: < > <= >= == !=
        write(a);         // output
    } else {
        write(b);
    }
    while (a > 0) {       // loop
        a = a - 1;
    }

Data types: `int` and `float`. Every statement ends with `;`. Comments start with `//`.

## Compiler phases

| Phase | File | What it does |
|---|---|---|
| 1. Lexical analysis | `src/lexer.py` | Splits the source into tokens, reports unknown characters |
| 2. Syntax analysis | `src/parser.py` | Recursive-descent parser, builds the syntax tree (AST), reports grammar errors |
| 3. Semantic analysis | `src/semantic.py` | Symbol table: undeclared or duplicate variables, type compatibility, invalid assignment |
| 4. Intermediate code | `src/tac.py` | Translates the AST into three-address code with temporary variables and labels |
| 5. Optimization | `src/optimizer.py` | Constant folding, algebraic simplification, copy/constant propagation, dead code removal |
| 6. Code generation | `src/codegen.py` | Translates the optimized TAC into NASM assembly |

`src/minilang.py` runs all phases on one file and prints the result of each.

## Tools used

- Python 3 (the compiler itself, standard library only, no compiler frameworks)
- NASM (assembler, turns the generated `.asm` into an object file)
- GCC (only used to link the object file with the C library for `printf` and `scanf`)
- Git and GitHub (version control and submission)
- Ubuntu on WSL 2 (Windows Subsystem for Linux) as the build environment
- Visual Studio Code (editor)

## How to run

Show every phase:

    python3 src/minilang.py tests/test4.mini

Show every phase, then assemble, link and run the program:

    python3 src/minilang.py tests/test4.mini --run

Compile and run in one step:

    ./run.sh tests/test4.mini

Requirements: `python3`, `nasm`, `gcc` and `libc6-dev` (Ubuntu: `sudo apt install nasm gcc python3 libc6-dev`).

## Test programs (`tests/`)

| File | Purpose |
|---|---|
| `test1.mini` | Variables, assignment, arithmetic |
| `test2.mini` | `read`, `if/else` and `while` (give it a number as input) |
| `test3.mini` | Gives the optimizer something to improve (7 instructions become 1) |
| `test4.mini` | `while` loop, float math, `if/else`, runs without input |
| `lex_error.mini` | Lexical error: unexpected character |
| `syntax_error.mini` | Syntax error: missing semicolon |
| `semantic_error.mini` | Semantic errors: duplicate, undeclared variable, float into int |

## Example: from statement to assembly

Mini-lang:

    b = 2.5 * a;

Three-address code:

    t1 = 2.5 * a
    b = t1

Assembly:

    movsd xmm0, [fc1]              ; load 2.5
    cvtsi2sd xmm1, qword [v_a]     ; load a as a float
    mulsd xmm0, xmm1               ; multiply
    movsd [v_t1], xmm0             ; store in t1
    movsd xmm0, [v_t1]
    movsd [v_b], xmm0              ; b = t1

## Limitations

- One global scope (no functions or nested scopes)
- `int` and `float` are 64-bit; putting a `float` into an `int` variable is a semantic error
- Syntax errors stop at the first error found
