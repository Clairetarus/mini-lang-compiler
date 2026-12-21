# src/tac.py
# STEP 4: THREE-ADDRESS CODE (TAC)
# We walk the tree and write simple instructions, one small operation per line.
# Each instruction is stored as 4 parts: (operation, argument1, argument2, result)

from semantic import analyze


class TACGenerator:
    def __init__(self, symbols):
        self.code = []                # the list of instructions we produce
        self.types = dict(symbols)    # type of every variable AND temporary
        self.temp_count = 0           # so we can make t1, t2, t3 ...
        self.label_count = 0          # so we can make L1, L2, L3 ...

    # ---------- helpers ----------
    def new_temp(self, var_type):
        self.temp_count += 1
        name = f"t{self.temp_count}"
        self.types[name] = var_type
        return name

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op, arg1=None, arg2=None, result=None):
        """Add one instruction to the list."""
        self.code.append((op, arg1, arg2, result))

    # ---------- statements ----------
    def gen(self, node):
        kind = node.kind

        if kind in ("Program", "Block"):
            for child in node.children:
                self.gen(child)

        elif kind == "Declare":                   # int a = 5;
            if node.children:                     # (int a;  makes no code)
                name = node.value.split()[1]
                place, _ = self.gen_expr(node.children[0])
                self.emit("=", place, None, name)

        elif kind == "Assign":                    # a = a + 1;
            place, _ = self.gen_expr(node.children[0])
            self.emit("=", place, None, node.value)

        elif kind == "Read":                      # read(a);
            self.emit("read", None, None, node.value)

        elif kind == "Write":                     # write(a);
            place, _ = self.gen_expr(node.children[0])
            self.emit("write", place)

        elif kind == "If":
            cond, _ = self.gen_expr(node.children[0])
            if len(node.children) == 3:           # if ... else ...
                else_label = self.new_label()
                end_label = self.new_label()
                self.emit("ifFalse", cond, None, else_label)   # condition false? go to else
                self.gen(node.children[1])                     # the "then" part
                self.emit("goto", None, None, end_label)       # skip over the else part
                self.emit("label", None, None, else_label)
                self.gen(node.children[2])                     # the "else" part
                self.emit("label", None, None, end_label)
            else:                                 # if ... (no else)
                end_label = self.new_label()
                self.emit("ifFalse", cond, None, end_label)
                self.gen(node.children[1])
                self.emit("label", None, None, end_label)

        elif kind == "While":
            start_label = self.new_label()
            end_label = self.new_label()
            self.emit("label", None, None, start_label)        # top of the loop
            cond, _ = self.gen_expr(node.children[0])
            self.emit("ifFalse", cond, None, end_label)        # condition false? leave the loop
            self.gen(node.children[1])                         # the loop body
            self.emit("goto", None, None, start_label)         # go back and test again
            self.emit("label", None, None, end_label)

    # ---------- expressions ----------
    def gen_expr(self, node):
        """Write code for an expression. Return (where the answer is, its type)."""
        if node.kind == "Int":
            return node.value, "int"
        if node.kind == "Float":
            return node.value, "float"
        if node.kind == "Var":
            return node.value, self.types[node.value]

        # BinOp or Compare: do the left side, the right side, then the operation
        left, left_type = self.gen_expr(node.children[0])
        right, right_type = self.gen_expr(node.children[1])
        if node.kind == "Compare":
            result_type = "int"
        elif "float" in (left_type, right_type):
            result_type = "float"
        else:
            result_type = "int"
        temp = self.new_temp(result_type)
        self.emit(node.value, left, right, temp)
        return temp, result_type


def format_instruction(ins):
    """Turn one instruction into readable text."""
    op, a, b, r = ins
    if op == "label":
        return f"{r}:"
    if op == "goto":
        return f"    goto {r}"
    if op == "ifFalse":
        return f"    ifFalse {a} goto {r}"
    if op == "read":
        return f"    read {r}"
    if op == "write":
        return f"    write {a}"
    if op == "=":
        return f"    {r} = {a}"
    return f"    {r} = {a} {op} {b}"


def generate_tac(source):
    """Lex, parse, check, then make TAC. Returns (code, types, errors)."""
    tree, symbols, errors = analyze(source)
    if errors:
        return None, {}, errors
    generator = TACGenerator(symbols)
    generator.gen(tree)
    return generator.code, generator.types, []


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        code, types, errors = generate_tac(f.read())
    if errors:
        print("=== ERRORS ===")
        for e in errors:
            print(e)
    else:
        print("=== THREE-ADDRESS CODE ===")
        for instruction in code:
            print(format_instruction(instruction))
