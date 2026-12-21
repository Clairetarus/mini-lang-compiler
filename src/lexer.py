# src/lexer.py
# Phase 1: Lexical analysis. Turns source text into a list of tokens.

KEYWORDS = {"int", "float", "if", "else", "while", "read", "write"}

# Operators made of two characters must be checked BEFORE one-character ones,
# otherwise "<=" would be read as "<" followed by "=".
TWO_CHAR_OPS = {"==", "!=", "<=", ">="}
ONE_CHAR_SYMBOLS = set("+-*/=<>(){};")


class Token:
    def __init__(self, type, value, line):
        self.type = type    # e.g. "IDENT", "INT_LIT", "int", "+"
        self.value = value  # the actual text, e.g. "a" or "5"
        self.line = line    # line number in the source

    def __repr__(self):
        return f"Line {self.line:<3} {self.type:<10} {self.value!r}"


def tokenize(source):
    tokens = []
    errors = []
    i = 0
    line = 1
    n = len(source)

    while i < n:
        ch = source[i]

        # 1. Newlines and whitespace: count lines, otherwise ignore
        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch in " \t\r":
            i += 1
            continue

        # 2. Comments: // until the end of the line
        if source.startswith("//", i):
            while i < n and source[i] != "\n":
                i += 1
            continue

        # 3. Words: keywords or identifiers (variable names)
        if ch.isalpha() or ch == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
            word = source[start:i]
            if word in KEYWORDS:
                tokens.append(Token(word, word, line))
            else:
                tokens.append(Token("IDENT", word, line))
            continue

        # 4. Numbers: integers like 42 or floats like 3.14
        if ch.isdigit():
            start = i
            while i < n and source[i].isdigit():
                i += 1
            if i < n and source[i] == ".":
                i += 1
                if i >= n or not source[i].isdigit():
                    errors.append(f"Lexical error on line {line}: malformed number '{source[start:i]}'")
                    continue
                while i < n and source[i].isdigit():
                    i += 1
                tokens.append(Token("FLOAT_LIT", source[start:i], line))
            else:
                tokens.append(Token("INT_LIT", source[start:i], line))
            continue

        # 5. Two-character operators, then one-character symbols
        two = source[i:i + 2]
        if two in TWO_CHAR_OPS:
            tokens.append(Token(two, two, line))
            i += 2
            continue
        if ch in ONE_CHAR_SYMBOLS:
            tokens.append(Token(ch, ch, line))
            i += 1
            continue

        # 6. Anything else is not part of Mini-lang
        errors.append(f"Lexical error on line {line}: unexpected character '{ch}'")
        i += 1

    tokens.append(Token("EOF", "", line))   # marks the end of input
    return tokens, errors


if __name__ == "__main__":
    import sys
    with open(sys.argv[1]) as f:
        source = f.read()
    tokens, errors = tokenize(source)
    print("=== TOKENS ===")
    for t in tokens:
        print(t)
    if errors:
        print("\n=== ERRORS ===")
        for e in errors:
            print(e)
