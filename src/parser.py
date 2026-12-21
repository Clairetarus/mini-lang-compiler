# src/parser.py
# STEP 2: THE PARSER
# The lexer gave us a list of words (tokens).
# The parser checks that the words make a valid Mini-lang "sentence"
# and builds a tree (the AST) that shows how the program is structured.

from lexer import tokenize


class Node:
    """One box in the tree. Example: Node("Assign", "b", [expression])."""
    def __init__(self, kind, value=None, children=None, line=0):
        self.kind = kind                 # what kind of box: "Assign", "If", "Int" ...
        self.value = value               # extra detail: a name, a number, an operator
        self.children = children or []   # the boxes inside this box
        self.line = line                 # which line of the source it came from


def show_tree(node, depth=0):
    """Print the tree, indenting each level so you can see the structure."""
    text = node.kind
    if node.value is not None:
        text += ": " + str(node.value)
    print("  " * depth + text)
    for child in node.children:
        show_tree(child, depth + 1)


class MiniSyntaxError(Exception):
    """Raised when the program breaks a grammar rule."""
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0          # which token we are looking at

    # ---------- small helpers ----------
    def look(self):
        """Peek at the current token without moving."""
        return self.tokens[self.pos]

    def is_a(self, *types):
        """Is the current token one of these types?"""
        return self.look().type in types

    def take(self):
        """Return the current token and move to the next one."""
        token = self.tokens[self.pos]
        if token.type != "EOF":
            self.pos += 1
        return token

    def expect(self, type, description):
        """The next token MUST be this type, otherwise report an error."""
        if self.is_a(type):
            return self.take()
        found = self.look()
        line = found.line
        if type == ";":
            line = self.tokens[self.pos - 1].line   # a missing ';' belongs to the previous line
        self.error(line, f"expected {description} but found {self.describe(found)}")

    def describe(self, token):
        return "end of file" if token.type == "EOF" else f"'{token.value}'"

    def error(self, line, message):
        raise MiniSyntaxError(f"Syntax error on line {line}: {message}")

    # ---------- the grammar: one function per rule ----------
    def parse_program(self):
        statements = []
        while not self.is_a("EOF"):
            statements.append(self.parse_statement())
        return Node("Program", children=statements)

    def parse_statement(self):
        token = self.look()
        if token.type in ("int", "float"):
            return self.parse_declaration()
        if token.type == "IDENT":
            return self.parse_assignment()
        if token.type == "read":
            return self.parse_read()
        if token.type == "write":
            return self.parse_write()
        if token.type == "if":
            return self.parse_if()
        if token.type == "while":
            return self.parse_while()
        self.error(token.line, f"unexpected {self.describe(token)}")

    # int a;      or      int a = 5;
    def parse_declaration(self):
        type_token = self.take()
        name = self.expect("IDENT", "a variable name")
        children = []
        if self.is_a("="):
            self.take()
            children.append(self.parse_expression())
        self.expect(";", "';'")
        return Node("Declare", f"{type_token.type} {name.value}", children, type_token.line)

    # a = a + 1;
    def parse_assignment(self):
        name = self.take()
        self.expect("=", "'='")
        value = self.parse_expression()
        self.expect(";", "';'")
        return Node("Assign", name.value, [value], name.line)

    # read(a);
    def parse_read(self):
        keyword = self.take()
        self.expect("(", "'('")
        name = self.expect("IDENT", "a variable name")
        self.expect(")", "')'")
        self.expect(";", "';'")
        return Node("Read", name.value, line=keyword.line)

    # write(a + 1);
    def parse_write(self):
        keyword = self.take()
        self.expect("(", "'('")
        value = self.parse_expression()
        self.expect(")", "')'")
        self.expect(";", "';'")
        return Node("Write", children=[value], line=keyword.line)

    # if (a > 3) { ... } else { ... }
    def parse_if(self):
        keyword = self.take()
        self.expect("(", "'('")
        condition = self.parse_condition()
        self.expect(")", "')'")
        children = [condition, self.parse_block()]
        if self.is_a("else"):
            self.take()
            children.append(self.parse_block())
        return Node("If", children=children, line=keyword.line)

    # while (a > 0) { ... }
    def parse_while(self):
        keyword = self.take()
        self.expect("(", "'('")
        condition = self.parse_condition()
        self.expect(")", "')'")
        body = self.parse_block()
        return Node("While", children=[condition, body], line=keyword.line)

    # { statement statement ... }
    def parse_block(self):
        open_brace = self.expect("{", "'{'")
        statements = []
        while not self.is_a("}"):
            statements.append(self.parse_statement())
        self.expect("}", "'}'")
        return Node("Block", children=statements, line=open_brace.line)

    # a > 3
    def parse_condition(self):
        left = self.parse_expression()
        if not self.is_a("<", ">", "<=", ">=", "==", "!="):
            found = self.look()
            self.error(found.line, f"expected a comparison (like >) but found {self.describe(found)}")
        op = self.take()
        right = self.parse_expression()
        return Node("Compare", op.type, [left, right], op.line)

    # Math. It is split in 3 levels so that * and / happen BEFORE + and -.
    # That is why 2 + 3 * 4 means 2 + (3 * 4).
    def parse_expression(self):             # level 1: + and -
        node = self.parse_term()
        while self.is_a("+", "-"):
            op = self.take()
            node = Node("BinOp", op.type, [node, self.parse_term()], op.line)
        return node

    def parse_term(self):                   # level 2: * and /
        node = self.parse_factor()
        while self.is_a("*", "/"):
            op = self.take()
            node = Node("BinOp", op.type, [node, self.parse_factor()], op.line)
        return node

    def parse_factor(self):                 # level 3: a number, a variable, or (...)
        token = self.look()
        if token.type == "INT_LIT":
            self.take()
            return Node("Int", token.value, line=token.line)
        if token.type == "FLOAT_LIT":
            self.take()
            return Node("Float", token.value, line=token.line)
        if token.type == "IDENT":
            self.take()
            return Node("Var", token.value, line=token.line)
        if token.type == "(":
            self.take()
            node = self.parse_expression()
            self.expect(")", "')'")
            return node
        self.error(token.line, f"unexpected {self.describe(token)}")


def parse_source(source):
    """Lex then parse. Returns (tree, errors)."""
    tokens, lex_errors = tokenize(source)
    if lex_errors:
        return None, lex_errors            # no point parsing if the lexer found problems
    try:
        return Parser(tokens).parse_program(), []
    except MiniSyntaxError as e:
        return None, [str(e)]


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        tree, errors = parse_source(f.read())
    if errors:
        print("=== ERRORS ===")
        for e in errors:
            print(e)
    else:
        print("=== SYNTAX TREE ===")
        show_tree(tree)
