import re
import sys


KEYWORDS = {"if", "else", "while", "return", "let"}
PATTERN = re.compile(r"(?P<SPACE>\s+)|(?P<NUMBER>\d+(?:\.\d+)?)|(?P<ID>[A-Za-z_][A-Za-z_0-9]*)|(?P<OP>[+*/-])|(?P<ASSIGN>=)|(?P<LPAREN>\()|(?P<RPAREN>\))|(?P<SEP>;)")
VALUES = {"x": 10, "y": 8, "z": 4}


def lexer(code):
    tokens = []
    pos = 0
    while pos < len(code):
        match = PATTERN.match(code, pos)
        if not match:
            raise ValueError(f"Lexical error: {code[pos]!r} at position {pos}")
        kind, value = match.lastgroup, match.group()
        if kind != "SPACE":
            if kind == "ID" and value in KEYWORDS:
                kind = "KEYWORD"
            tokens.append((kind, value, pos))
        pos = match.end()
    return tokens


def check_parentheses(expression, trace=False):
    stack = []
    for pos, char in enumerate(expression):
        if char == "(":
            stack.append(char)
            if trace:
                print(f"PUSH {char} -> {stack}")
        elif char == ")":
            if not stack:
                if trace:
                    print(f"Unmatched ) at position {pos}")
                return False
            stack.pop()
            if trace:
                print(f"POP  ( -> {stack}")
    return not stack


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.index = 0

    def peek(self):
        return self.tokens[self.index][1] if self.index < len(self.tokens) else None

    def take(self):
        token = self.tokens[self.index]
        self.index += 1
        return token

    def expect(self, value):
        if self.peek() != value:
            raise ValueError(f"Syntax error: expected {value!r}, got {self.peek()!r}")
        self.take()

    def E(self):
        return self.E_prime(self.T())

    def E_prime(self, left):
        while self.peek() in ("+", "-"):
            op = self.take()[1]
            left = (op, left, self.T())
        return left

    def T(self):
        return self.T_prime(self.F())

    def T_prime(self, left):
        while self.peek() in ("*", "/"):
            op = self.take()[1]
            left = (op, left, self.F())
        return left

    def F(self):
        if self.peek() == "(":
            self.take()
            node = self.E()
            self.expect(")")
            return node
        if self.index < len(self.tokens):
            kind, value, pos = self.tokens[self.index]
            if kind in ("ID", "NUMBER"):
                self.take()
                return (kind, value)
        raise ValueError(f"Syntax error: expected identifier, number or '(', got {self.peek()!r}")

    def parse(self):
        node = self.E()
        if self.peek() is not None:
            raise ValueError(f"Syntax error: unexpected {self.peek()!r}")
        return node


def analyze(expression):
    tokens = lexer(expression)
    if not check_parentheses(expression):
        raise ValueError("Syntax error: unbalanced parentheses")
    return Parser(tokens).parse()


def evaluate_node(node, variables):
    op = node[0]
    if op == "NUMBER":
        return float(node[1]) if "." in node[1] else int(node[1])
    if op == "ID":
        if node[1] not in variables:
            raise ValueError(f"Unknown variable: {node[1]}")
        return variables[node[1]]
    left = evaluate_node(node[1], variables)
    right = evaluate_node(node[2], variables)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    if op == "*":
        return left * right
    if right == 0:
        raise ValueError("Division by zero")
    return left / right


def evaluate(expression, variables=None):
    return evaluate_node(analyze(expression), VALUES if variables is None else variables)


def bottom_up(word, trace=False):
    stack = []
    for symbol in word:
        if symbol not in "ab":
            if trace:
                print(f"Invalid symbol: {symbol}")
            return False
        stack.append(symbol)
        if trace:
            print(f"SHIFT {symbol} -> {''.join(stack)}")
        while True:
            if stack[-2:] == ["a", "b"]:
                stack[-2:] = ["S"]
                rule = "S -> ab"
            elif stack[-3:] == ["a", "S", "b"]:
                stack[-3:] = ["S"]
                rule = "S -> aSb"
            else:
                break
            if trace:
                print(f"REDUCE {rule} -> {''.join(stack)}")
    return stack == ["S"]


def show_tokens(code):
    tokens = lexer(code)
    for kind, value, pos in tokens:
        print(f"{value:<10} {kind:<10} {pos}")
    print(f"Total tokens: {len(tokens)}")


def demo():
    print("LEXICAL ANALYSIS")
    show_tokens("x = 10 + 5 * (y - 2)\ny = 8\nresult = x / 2")
    try:
        lexer("x = 4 @ 2")
    except ValueError as error:
        print(error)
    print("\nPARENTHESES")
    for expr in ["(10 + 5) * (8 - 2)", "((a + b) * (c - d))", "(10 + 5", "10 + 5)", "((10 + 5) * (8 - 2))"]:
        print(expr)
        print("BALANCED" if check_parentheses(expr, True) else "INVALID")
    print("\nTOP-DOWN")
    for expr in ["10 + 5 * 2", "(10 + 5) * 2", "x + y / 2", "10 + * 5", "(10 + 5", "10 + 5)", "10 ++ 5"]:
        try:
            analyze(expr)
            print(f"{expr}: ACCEPTED")
        except ValueError:
            print(f"{expr}: REJECTED")
    print("\nBOTTOM-UP")
    for word in ["ab", "aabb", "aaabbb", "aaaabbbb", "aab", "abb", "abab"]:
        print(f"Word: {word}")
        print("ACCEPTED" if bottom_up(word, True) else "REJECTED")
    print("\nEVALUATION")
    for expr in ["10 + 5 * 2", "(10 + 5) * 2", "x + y * z", "(x + y) / 2", "100 / (z - 4)", "x @ 2", "10 + * 5"]:
        try:
            print(f"{expr} = {evaluate(expr)}")
        except ValueError as error:
            print(f"{expr}: {error}")


def main():
    if "--demo" in sys.argv:
        demo()
        return
    variables = VALUES.copy()
    while True:
        try:
            expression = input("Expression (empty to exit): ").strip()
        except EOFError:
            break
        if not expression:
            break
        try:
            show_tokens(expression)
            tokens = lexer(expression)
            if tokens and tokens[-1][0] == "SEP":
                tokens = tokens[:-1]
            if not check_parentheses(expression):
                raise ValueError("Syntax error: unbalanced parentheses")
            if len(tokens) >= 2 and tokens[0][0] == "ID" and tokens[1][0] == "ASSIGN":
                name = tokens[0][1]
                tree = Parser(tokens[2:]).parse()
                variables[name] = evaluate_node(tree, variables)
                print(f"{name} = {variables[name]}")
            else:
                print(f"Result: {evaluate_node(Parser(tokens).parse(), variables)}")
        except ValueError as error:
            print(error)


if __name__ == "__main__":
    main()
