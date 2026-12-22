# src/optimizer.py
# STEP 5: CODE OPTIMIZATION
# We take the TAC and make it shorter WITHOUT changing what the program does.
# Four simple techniques, repeated until nothing more can be improved:
#   1. Constant folding            3 * 4        ->  12
#   2. Algebraic simplification    x * 1        ->  x
#   3. Copy/constant propagation   y = x ... y  ->  ... x
#   4. Dead code removal           delete results that nobody uses

from tac import generate_tac, format_instruction

BINARY_OPS = ("+", "-", "*", "/", "<", ">", "<=", ">=", "==", "!=")


# ---------- small helpers ----------
def is_literal(text):
    """A literal is a number like 5 or 2.5. Names start with a letter or _."""
    return text is not None and not (text[0].isalpha() or text[0] == "_")


def number(text):
    return float(text) if "." in text else int(text)


def type_of(name, types):
    if name in types:
        return types[name]
    return "float" if "." in name else "int"


# ---------- technique 1: constant folding ----------
def fold(op, a, b):
    """Do the math now. Returns the answer as text, or None if we should not."""
    x, y = number(a), number(b)
    if op == "+":
        result = x + y
    elif op == "-":
        result = x - y
    elif op == "*":
        result = x * y
    elif op == "/":
        if y == 0:
            return None                      # never divide by zero at compile time
        if isinstance(x, int) and isinstance(y, int):
            quotient = abs(x) // abs(y)      # int division cuts off the decimals
            result = quotient if (x < 0) == (y < 0) else -quotient
        else:
            result = x / y
    elif op == "<":
        return "1" if x < y else "0"
    elif op == ">":
        return "1" if x > y else "0"
    elif op == "<=":
        return "1" if x <= y else "0"
    elif op == ">=":
        return "1" if x >= y else "0"
    elif op == "==":
        return "1" if x == y else "0"
    elif op == "!=":
        return "1" if x != y else "0"
    text = str(result)
    if "e" in text or "inf" in text or "nan" in text:
        return None                          # odd-looking number: leave it alone
    return text


# ---------- technique 2: algebraic simplification ----------
def simplify(op, a, b):
    """Return what the instruction equals if it is a pointless operation, else None."""
    if op == "+" and b == "0":
        return a                             # x + 0
    if op == "+" and a == "0":
        return b                             # 0 + x
    if op == "-" and b == "0":
        return a                             # x - 0
    if op == "*" and b == "1":
        return a                             # x * 1
    if op == "*" and a == "1":
        return b                             # 1 * x
    if op == "/" and b == "1":
        return a                             # x / 1
    return None


def fold_and_simplify(code, stats):
    new_code, changed = [], False
    for op, a, b, r in code:
        if op in BINARY_OPS:
            if is_literal(a) and is_literal(b):
                answer = fold(op, a, b)
                if answer is not None:
                    op, a, b = "=", answer, None
                    stats["folded"] += 1
                    changed = True
            else:
                same_as = simplify(op, a, b)
                if same_as is not None:
                    op, a, b = "=", same_as, None
                    stats["simplified"] += 1
                    changed = True
        new_code.append((op, a, b, r))
    return new_code, changed


# ---------- technique 3: copy / constant propagation ----------
def propagate(code, types, stats):
    known = {}      # e.g. {"y": "x"} means "y is currently just a copy of x"
    new_code, changed = [], False

    def forget(name):
        """name is about to get a new value, so facts about it are now wrong."""
        known.pop(name, None)
        for key in [k for k, v in known.items() if v == name]:
            del known[key]

    for op, a, b, r in code:
        if op == "label":
            known = {}                       # we can arrive here from many places
        # use what we know
        new_a = known.get(a, a) if a is not None else None
        new_b = known.get(b, b) if b is not None else None
        if new_a != a:
            stats["propagated"] += 1
            changed = True
        if new_b != b:
            stats["propagated"] += 1
            changed = True
        a, b = new_a, new_b
        # learn from this instruction
        if op in BINARY_OPS or op in ("=", "read"):
            forget(r)
        if op == "=" and a != r and type_of(a, types) == type_of(r, types):
            known[r] = a                     # only if the types match, to stay safe
        if op == "goto":
            known = {}
        new_code.append((op, a, b, r))
    return new_code, changed


# ---------- technique 4: dead code removal ----------
def remove_dead(code, stats):
    changed = False
    while True:
        used = set()
        for op, a, b, r in code:
            used.update(x for x in (a, b) if x is not None)
        kept = [ins for ins in code
                if ins[0] in ("label", "goto", "ifFalse", "read", "write") or ins[3] in used]
        if len(kept) == len(code):
            return code, changed
        stats["removed"] += len(code) - len(kept)
        code, changed = kept, True


# ---------- run all techniques until nothing changes ----------
def optimize(code, types):
    stats = {"folded": 0, "simplified": 0, "propagated": 0, "removed": 0}
    changed = True
    while changed:
        code, c1 = fold_and_simplify(code, stats)
        code, c2 = propagate(code, types, stats)
        code, c3 = remove_dead(code, stats)
        changed = c1 or c2 or c3
    return code, stats


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        code, types, errors = generate_tac(f.read())
    if errors:
        print("=== ERRORS ===")
        for e in errors:
            print(e)
    else:
        print("=== ORIGINAL TAC ===")
        for ins in code:
            print(format_instruction(ins))
        optimized, stats = optimize(code, types)
        print("\n=== OPTIMIZED TAC ===")
        for ins in optimized:
            print(format_instruction(ins))
        print(f"\nInstructions: {len(code)} -> {len(optimized)}")
        print(f"Constant folding:           {stats['folded']}")
        print(f"Algebraic simplification:   {stats['simplified']}")
        print(f"Copy/constant propagation:  {stats['propagated']}")
        print(f"Dead code removed:          {stats['removed']}")
