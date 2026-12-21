# src/semantic.py
# STEP 3: SEMANTIC ANALYSIS
# The parser checked the grammar. Now we check that the program makes SENSE.
# We walk through the tree and keep a "symbol table":
# a dictionary that remembers each variable's name and type.

from parser import parse_source


class SemanticChecker:
    def __init__(self):
        self.symbols = {}    # symbol table, e.g. {"a": "int", "b": "float"}
        self.errors = []     # every problem we find

    def error(self, line, message):
        self.errors.append(f"Semantic error on line {line}: {message}")

    # ---------- walk the statements ----------
    def check(self, node):
        kind = node.kind

        if kind in ("Program", "Block"):
            for child in node.children:
                self.check(child)

        elif kind == "Declare":                      # int a;   or   int a = 5;
            var_type, name = node.value.split()
            value_type = None
            if node.children:
                value_type = self.type_of(node.children[0])   # check the value first
            if name in self.symbols:
                self.error(node.line, f"variable '{name}' is already declared")
            else:
                self.symbols[name] = var_type                 # remember it
                self.check_fits(var_type, value_type, name, node.line)

        elif kind == "Assign":                       # a = a + 1;
            value_type = self.type_of(node.children[0])
            if node.value not in self.symbols:
                self.error(node.line, f"variable '{node.value}' is not declared")
            else:
                self.check_fits(self.symbols[node.value], value_type, node.value, node.line)

        elif kind == "Read":                         # read(a);
            if node.value not in self.symbols:
                self.error(node.line, f"variable '{node.value}' is not declared")

        elif kind == "Write":                        # write(a);
            self.type_of(node.children[0])

        elif kind in ("If", "While"):
            self.type_of(node.children[0])           # the condition
            for block in node.children[1:]:
                self.check(block)

    # ---------- work out the type of an expression ----------
    def type_of(self, node):
        """Return "int" or "float". Return None if the expression has an error."""
        if node.kind == "Int":
            return "int"
        if node.kind == "Float":
            return "float"
        if node.kind == "Var":
            if node.value not in self.symbols:
                self.error(node.line, f"variable '{node.value}' is not declared")
                return None
            return self.symbols[node.value]
        if node.kind in ("BinOp", "Compare"):
            left = self.type_of(node.children[0])
            right = self.type_of(node.children[1])
            if left is None or right is None:
                return None
            if node.kind == "Compare":
                return "int"
            # int + int = int, but if either side is a float the result is a float
            return "float" if "float" in (left, right) else "int"

    def check_fits(self, var_type, value_type, name, line):
        """Can this value be stored in this variable?"""
        if value_type is None:
            return                                   # an error was already reported
        if var_type == "int" and value_type == "float":
            self.error(line, f"cannot put a float value into int variable '{name}'")


def analyze(source):
    """Lex, parse, then check. Returns (tree, symbols, errors)."""
    tree, errors = parse_source(source)
    if errors:
        return None, {}, errors
    checker = SemanticChecker()
    checker.check(tree)
    return tree, checker.symbols, checker.errors


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        tree, symbols, errors = analyze(f.read())
    if errors:
        print("=== ERRORS ===")
        for e in errors:
            print(e)
    else:
        print("=== NO ERRORS: the program makes sense ===")
    if symbols:
        print("\n=== SYMBOL TABLE ===")
        for name, var_type in symbols.items():
            print(f"  {name}: {var_type}")
