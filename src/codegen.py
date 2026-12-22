# src/codegen.py
# STEP 6: ASSEMBLY (TARGET CODE) GENERATION
# We translate the optimized TAC into NASM assembly for 64-bit Linux.
#
# The rule is simple. For every TAC line:
#   1. LOAD the values from memory into CPU registers
#   2. DO the calculation
#   3. STORE the answer back into memory
#
# Whole numbers (int) use the general registers: rax, rcx, rsi ...
# Decimal numbers (float) use the xmm registers: xmm0, xmm1 ...

import os
import sys
from tac import generate_tac, format_instruction
from optimizer import optimize, is_literal


class CodeGenerator:
    def __init__(self, code, types):
        self.code = code            # the optimized TAC
        self.types = types          # type of every variable and temporary
        self.lines = []             # the assembly lines we produce
        self.float_consts = {}      # decimal numbers that must be stored in memory

    # ---------- helpers ----------
    def emit(self, text):
        self.lines.append("    " + text)

    def operand_type(self, operand):
        """Is this operand an int or a float?"""
        if is_literal(operand):
            return "float" if "." in operand else "int"
        return self.types[operand]

    def float_const(self, text):
        """Decimal numbers cannot be written inside an instruction, so we store them."""
        value = repr(float(text))
        if value not in self.float_consts:
            self.float_consts[value] = f"fc{len(self.float_consts) + 1}"
        return self.float_consts[value]

    def load_int(self, reg, operand):
        """Put a whole number into a register."""
        if is_literal(operand):
            self.emit(f"mov {reg}, {operand}")
        else:
            self.emit(f"mov {reg}, [v_{operand}]")

    def load_float(self, xmm, operand):
        """Put a decimal number into a register (converting ints if needed)."""
        if is_literal(operand):
            self.emit(f"movsd {xmm}, [{self.float_const(operand)}]")
        elif self.types[operand] == "float":
            self.emit(f"movsd {xmm}, [v_{operand}]")
        else:
            self.emit(f"cvtsi2sd {xmm}, qword [v_{operand}]")

    # ---------- translate one TAC instruction ----------
    def translate(self, instruction):
        op, a, b, r = instruction
        if op == "label":
            self.lines.append(f"{r}:")
            return
        # keep the TAC line as a comment, so you can see TAC -> assembly side by side
        self.lines.append(f"    ; {format_instruction(instruction).strip()}")

        if op == "goto":
            self.emit(f"jmp {r}")
        elif op == "ifFalse":
            self.load_int("rax", a)
            self.emit("cmp rax, 0")
            self.emit(f"je {r}")                 # condition was false: jump
        elif op == "read":
            self.gen_read(r)
        elif op == "write":
            self.gen_write(a)
        elif op == "=":
            self.gen_assign(a, r)
        elif op in ("+", "-", "*", "/"):
            self.gen_arithmetic(op, a, b, r)
        else:
            self.gen_compare(op, a, b, r)

    def gen_assign(self, a, r):                  # r = a
        if self.types[r] == "float":
            self.load_float("xmm0", a)
            self.emit(f"movsd [v_{r}], xmm0")
        else:
            if self.operand_type(a) == "float":
                self.load_float("xmm0", a)
                self.emit("cvttsd2si rax, xmm0")
            else:
                self.load_int("rax", a)
            self.emit(f"mov [v_{r}], rax")

    def gen_arithmetic(self, op, a, b, r):       # r = a op b
        if self.types[r] == "float":
            self.load_float("xmm0", a)
            self.load_float("xmm1", b)
            instruction = {"+": "addsd", "-": "subsd", "*": "mulsd", "/": "divsd"}[op]
            self.emit(f"{instruction} xmm0, xmm1")
            self.emit(f"movsd [v_{r}], xmm0")
        else:
            self.load_int("rax", a)
            self.load_int("rcx", b)
            if op == "+":
                self.emit("add rax, rcx")
            elif op == "-":
                self.emit("sub rax, rcx")
            elif op == "*":
                self.emit("imul rax, rcx")
            else:
                self.emit("cqo")                 # prepare rax for division
                self.emit("idiv rcx")
            self.emit(f"mov [v_{r}], rax")

    def gen_compare(self, op, a, b, r):          # r = (a < b) gives 1 or 0
        if "float" in (self.operand_type(a), self.operand_type(b)):
            self.load_float("xmm0", a)
            self.load_float("xmm1", b)
            self.emit("ucomisd xmm0, xmm1")
            setcc = {"<": "setb", ">": "seta", "<=": "setbe",
                     ">=": "setae", "==": "sete", "!=": "setne"}[op]
        else:
            self.load_int("rax", a)
            self.load_int("rcx", b)
            self.emit("cmp rax, rcx")
            setcc = {"<": "setl", ">": "setg", "<=": "setle",
                     ">=": "setge", "==": "sete", "!=": "setne"}[op]
        self.emit(f"{setcc} al")                 # al = 1 if true, otherwise 0
        self.emit("movzx rax, al")
        self.emit(f"mov [v_{r}], rax")

    def gen_read(self, name):                    # read(name): ask C's scanf
        fmt = "fmt_read_float" if self.types[name] == "float" else "fmt_read_int"
        self.emit(f"lea rdi, [{fmt}]")
        self.emit(f"lea rsi, [v_{name}]")
        self.emit("xor eax, eax")
        self.emit("call scanf wrt ..plt")

    def gen_write(self, a):                      # write(a): ask C's printf
        if self.operand_type(a) == "float":
            self.load_float("xmm0", a)
            self.emit("lea rdi, [fmt_float]")
            self.emit("mov eax, 1")              # tells printf one decimal argument follows
        else:
            self.load_int("rsi", a)
            self.emit("lea rdi, [fmt_int]")
            self.emit("xor eax, eax")
        self.emit("call printf wrt ..plt")

    # ---------- build the whole .asm file ----------
    def generate(self):
        for instruction in self.code:
            self.translate(instruction)

        out = [
            "; Generated by the Mini-lang compiler",
            "default rel",
            "extern printf",
            "extern scanf",
            "global main",
            "",
            "section .data                      ; fixed data: text formats and decimal constants",
            '    fmt_int:        db "%ld", 10, 0',
            '    fmt_float:      db "%f", 10, 0',
            '    fmt_read_int:   db "%ld", 0',
            '    fmt_read_float: db "%lf", 0',
        ]
        for value, label in self.float_consts.items():
            out.append(f"    {label}: dq {value}")
        out += ["", "section .bss                       ; one 8-byte slot for every variable"]
        for name in self.types:
            out.append(f"    v_{name}: resq 1")
        out += ["", "section .text                      ; the program itself", "main:",
                "    push rbp", "    mov rbp, rsp"]
        out += self.lines
        out += ["    xor eax, eax", "    pop rbp", "    ret", "",
                "section .note.GNU-stack noalloc noexec nowrite progbits"]
        return "\n".join(out) + "\n"


def compile_to_asm(source):
    """Run every phase. Returns (assembly text, errors)."""
    code, types, errors = generate_tac(source)
    if errors:
        return None, errors
    optimized, stats = optimize(code, types)
    return CodeGenerator(optimized, types).generate(), []


if __name__ == "__main__":
    path = sys.argv[1]
    with open(path) as f:
        asm, errors = compile_to_asm(f.read())
    if errors:
        print("=== ERRORS ===")
        for e in errors:
            print(e)
        sys.exit(1)
    name = os.path.splitext(os.path.basename(path))[0]
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
    os.makedirs(folder, exist_ok=True)
    out_path = os.path.join(folder, name + ".asm")
    with open(out_path, "w") as f:
        f.write(asm)
    print(f"Wrote output/{name}.asm")
