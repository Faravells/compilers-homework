import re
import tkinter as tk
from tkinter import font

# ============ ЛЕКСЕР ============
KEYWORDS = {'int', 'float', 'double', 'char', 'bool', 'void', 'auto', 'long', 'short',
            'unsigned', 'signed', 'if', 'else', 'while', 'for', 'return', 'break',
            'continue', 'true', 'false', 'nullptr', 'using', 'namespace', 'std'}

TOKEN_SPEC = [
    ('COMMENT', r'//[^\n]*|/\*.*?\*/'),
    ('SKIP', r'[ \t\r]+'),
    ('NEWLINE', r'\n'),
    ('CONSTANT', r'\d+\.\d*|\.\d+|\d+|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])\''),
    ('IDENT', r'[A-Za-z_]\w*'),
    ('OP', r'\+\+|--|<<|>>|<=|>=|==|!=|\+=|-=|\*=|/=|&&|\|\||[+\-*/%=<>!]'),
    ('DELIM', r'[(){};,]'),
]


def lexical_analysis(code):
    tokens = []
    line = 1
    regex = '|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_SPEC)
    for match in re.finditer(regex, code, re.DOTALL):
        kind = match.lastgroup
        value = match.group()
        if kind == 'NEWLINE':
            line += 1
        elif kind in ('SKIP', 'COMMENT'):
            line += value.count('\n')
        elif kind == 'IDENT':
            ttype = 'KEYWORD' if value in KEYWORDS else 'IDENTIFIER'
            tokens.append((ttype, value, line))
        elif kind == 'OP':
            tokens.append(('OPERATOR', value, line))
        elif kind == 'DELIM':
            tokens.append(('DELIMITER', value, line))
        elif kind == 'CONSTANT':
            tokens.append(('CONSTANT', value, line))
    return tokens


# ============ ПАРСЕР ============
class Parser:
    TYPES = {'int', 'float', 'double', 'char', 'bool', 'void', 'auto',
             'long', 'short', 'unsigned', 'signed'}

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self, offset=0):
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else None

    def eat(self, ttype=None, value=None):
        tok = self.peek()
        if not tok:
            raise SyntaxError("Неожиданный конец ввода")
        if ttype and tok[0] != ttype:
            raise SyntaxError(f"Ожидалось {ttype}, получено {tok[0]} в строке {tok[2]}")
        if value and tok[1] != value:
            raise SyntaxError(f"Ожидалось {value}, получено {tok[1]} в строке {tok[2]}")
        self.pos += 1
        return tok

    def match(self, *values):
        tok = self.peek()
        return tok and tok[1] in values

    # ---- ВЫРАЖЕНИЯ ----
    def parse_binary(self, next_level, ops, node_type='BinaryOperation'):
        left = next_level()
        while self.peek() and self.peek()[1] in ops:
            op = self.eat()[1]
            right = next_level()
            if node_type == 'BinaryOperation':
                left = {"type": node_type, "operator": op, "left": left, "right": right}
            else:
                left = {"type": node_type, "left": left, "right": right}
        return left

    def parse_expression(self):
        left = self.parse_logical_or()
        if self.peek() and self.peek()[1] in ('=', '+=', '-=', '*=', '/='):
            op = self.eat()[1]
            right = self.parse_expression()
            return {"type": "AssignmentExpression", "operator": op, "left": left, "right": right}
        return left

    def parse_logical_or(self):
        return self.parse_binary(self.parse_logical_and, ['||'], 'LogicalOr')

    def parse_logical_and(self):
        return self.parse_binary(self.parse_equality, ['&&'], 'LogicalAnd')

    def parse_equality(self):
        return self.parse_binary(self.parse_relational, ['==', '!='])

    def parse_relational(self):
        return self.parse_binary(self.parse_additive, ['<', '>', '<=', '>='])

    def parse_additive(self):
        return self.parse_binary(self.parse_multiplicative, ['+', '-'])

    def parse_multiplicative(self):
        return self.parse_binary(self.parse_unary, ['*', '/', '%'])

    def parse_unary(self):
        if self.peek() and self.peek()[1] in ('+', '-', '!', '~', '++', '--'):
            op = self.eat()[1]
            return {"type": "UnaryOperation", "operator": op, "operand": self.parse_unary()}
        return self.parse_primary()

    def parse_primary(self):
        tok = self.peek()
        if tok[0] == 'IDENTIFIER':
            name = self.eat()[1]
            if self.match('('):
                return self.parse_call(name)
            return {"type": "Identifier", "name": name}
        if tok[0] == 'CONSTANT' or (tok[0] == 'KEYWORD' and tok[1] in ('true', 'false', 'nullptr', 'endl')):
            return {"type": "Constant", "value": self.eat()[1]}
        if self.match('('):
            self.eat(value='(')
            expr = self.parse_expression()
            self.eat(value=')')
            return expr
        raise SyntaxError(f"Неожиданный токен: {tok}")

    def parse_call(self, name):
        self.eat(value='(')
        args = []
        while not self.match(')'):
            args.append(self.parse_expression())
            if self.match(','):
                self.eat(value=',')
        self.eat(value=')')
        return {"type": "FunctionCall", "name": name, "arguments": args}

    # ---- ИНСТРУКЦИИ ----
    def parse_statement(self):
        tok = self.peek()
        if not tok:
            return None

        # Игнорируем using namespace std;
        if tok[0] == 'KEYWORD' and tok[1] == 'using':
            self.eat(value='using')
            self.eat(value='namespace')
            self.eat(value='std')
            self.eat(value=';')
            return {"type": "EmptyStatement"}

        # Обработка cout << ...
        if tok[0] == 'IDENTIFIER' and tok[1] == 'cout':
            return self.parse_cout()

        # Обработка cin >> ...
        if tok[0] == 'IDENTIFIER' and tok[1] == 'cin':
            return self.parse_cin()

        # Определение функции: TYPE IDENTIFIER (
        if (tok[0] == 'KEYWORD' and tok[1] in self.TYPES and
                self.peek(1) and self.peek(1)[0] == 'IDENTIFIER' and
                self.peek(2) and self.peek(2)[1] == '('):
            return self.parse_function()

        if tok[0] == 'KEYWORD':
            if tok[1] in self.TYPES:
                return self.parse_declaration()
            if tok[1] == 'if':      return self.parse_if()
            if tok[1] == 'while':   return self.parse_while()
            if tok[1] == 'for':     return self.parse_for()
            if tok[1] == 'return':  return self.parse_return()
            if tok[1] == 'break':
                self.eat()
                self.eat(value=';')
                return {"type": "BreakStatement"}
            if tok[1] == 'continue':
                self.eat()
                self.eat(value=';')
                return {"type": "ContinueStatement"}

        if tok[1] == '{':
            return self.parse_block()
        if tok[1] == ';':
            self.eat(value=';')
            return {"type": "EmptyStatement"}

        expr = self.parse_expression()
        self.eat(value=';')
        return {"type": "ExpressionStatement", "expression": expr}

    def parse_cout(self):
        self.eat(ttype='IDENTIFIER', value='cout')
        expressions = []
        while self.match('<<'):
            self.eat(value='<<')
            expressions.append(self.parse_expression())
        self.eat(value=';')
        return {"type": "CoutStatement", "expressions": expressions}

    def parse_cin(self):
        self.eat(ttype='IDENTIFIER', value='cin')
        variables = []
        while self.match('>>'):
            self.eat(value='>>')
            variables.append(self.eat(ttype='IDENTIFIER')[1])
        self.eat(value=';')
        return {"type": "CinStatement", "variables": variables}

    def parse_block(self):
        self.eat(value='{')
        body = []
        while not self.match('}'):
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        self.eat(value='}')
        return {"type": "BlockStatement", "body": body}

    def parse_declaration(self):
        var_type = self.eat('KEYWORD')[1]
        declarations = []
        while True:
            name = self.eat('IDENTIFIER')[1]
            init = None
            if self.match('='):
                self.eat(value='=')
                init = self.parse_expression()
            declarations.append({"name": name, "init": init})
            if self.match(','):
                self.eat(value=',')
            else:
                break
        self.eat(value=';')
        return {"type": "VariableDeclaration", "var_type": var_type, "declarations": declarations}

    def parse_if(self):
        self.eat(value='if')
        self.eat(value='(')
        cond = self.parse_expression()
        self.eat(value=')')
        then = self.parse_statement()
        alt = None
        if self.match('else'):
            self.eat(value='else')
            alt = self.parse_statement()
        return {"type": "IfStatement", "condition": cond, "consequent": then, "alternate": alt}

    def parse_while(self):
        self.eat(value='while')
        self.eat(value='(')
        cond = self.parse_expression()
        self.eat(value=')')
        return {"type": "WhileStatement", "condition": cond, "body": self.parse_statement()}

    def parse_for(self):
        self.eat(value='for')
        self.eat(value='(')
        init = None
        if not self.match(';'):
            if self.peek()[0] == 'KEYWORD' and self.peek()[1] in self.TYPES:
                init = self.parse_declaration()
            else:
                init = self.parse_expression()
                self.eat(value=';')
        else:
            self.eat(value=';')
        cond = None if self.match(';') else self.parse_expression()
        self.eat(value=';')
        incr = None if self.match(')') else self.parse_expression()
        self.eat(value=')')
        return {"type": "ForStatement", "init": init, "condition": cond,
                "increment": incr, "body": self.parse_statement()}

    def parse_return(self):
        self.eat(value='return')
        value = None if self.match(';') else self.parse_expression()
        self.eat(value=';')
        return {"type": "ReturnStatement", "value": value}

    def parse_function(self):
        ret_type = self.eat('KEYWORD')[1]
        name = self.eat('IDENTIFIER')[1]
        self.eat(value='(')
        params = []
        while not self.match(')'):
            ptype = self.eat('KEYWORD')[1]
            pname = self.eat('IDENTIFIER')[1]
            params.append({"type": ptype, "name": pname})
            if self.match(','):
                self.eat(value=',')
        self.eat(value=')')
        return {"type": "FunctionDefinition", "return_type": ret_type,
                "name": name, "parameters": params, "body": self.parse_block()}

    def parse_program(self):
        body = []
        while self.pos < len(self.tokens):
            stmt = self.parse_statement()
            if stmt:
                body.append(stmt)
        return {"type": "Program", "body": body}


def syntaxical_analysis(tokens):
    return Parser(tokens).parse_program()


# ============ СЕМАНТИЧЕСКИЙ АНАЛИЗАТОР ============
class SemanticAnalyzer:
    NUMERIC = {'int', 'float', 'double', 'char'}

    def __init__(self):
        self.symbols = {}
        self.scope = "global"
        self.errors = []
        self.warnings = []
        self.current_function = None
        self.return_type = None
        self.loop_depth = 0

    def add_symbol(self, name, stype):
        key = (name, self.scope)
        if key in self.symbols:
            self.errors.append(f"Повторное объявление '{name}' в '{self.scope}'")
            return
        self.symbols[key] = {"type": stype, "initialized": stype == 'function', "scope": self.scope}

    def find_symbol(self, name):
        for (n, s), info in self.symbols.items():
            if n == name:
                return info
        return None

    def infer_type(self, expr):
        if not expr:
            return "void"
        t = expr['type']
        if t == 'Constant':
            v = expr['value']
            if v in ('true', 'false'): return 'bool'
            if v == 'endl': return 'void'
            if v.startswith('"'): return 'string'
            if v.startswith("'"): return 'char'
            if '.' in v: return 'float'
            if v.isdigit(): return 'int'
            return 'unknown'
        if t == 'Identifier':
            sym = self.find_symbol(expr['name'])
            if not sym:
                self.errors.append(f"Необъявленный идентификатор '{expr['name']}'")
                return 'unknown'
            return sym['type']
        if t == 'BinaryOperation':
            lt = self.infer_type(expr['left'])
            rt = self.infer_type(expr['right'])
            if expr['operator'] in ('<', '>', '<=', '>=', '==', '!='):
                return 'bool'
            if 'float' in (lt, rt) or 'double' in (lt, rt):
                return 'float'
            return 'int'
        if t in ('LogicalAnd', 'LogicalOr'):
            self.infer_type(expr['left'])
            self.infer_type(expr['right'])
            return 'bool'
        if t == 'UnaryOperation':
            return self.infer_type(expr['operand'])
        if t == 'AssignmentExpression':
            return self.infer_type(expr['left'])
        if t == 'FunctionCall':
            if not self.find_symbol(expr['name']):
                self.errors.append(f"Вызов необъявленной функции '{expr['name']}'")
            for arg in expr['arguments']:
                self.infer_type(arg)
            return 'int'
        return 'unknown'

    def check_types(self, expected, actual):
        if expected == actual:
            return True
        if expected in self.NUMERIC and actual in self.NUMERIC:
            self.warnings.append(f"Возможна потеря точности: {actual} -> {expected}")
            return True
        return False

    def analyze(self, node):
        if not node:
            return
        t = node['type']

        if t == 'Program':
            for s in node['body']:
                self.analyze(s)
            for (name, _), info in self.symbols.items():
                if not info['initialized'] and info['type'] != 'function':
                    self.warnings.append(f"Переменная '{name}' не инициализирована")

        elif t == 'VariableDeclaration':
            for d in node['declarations']:
                self.add_symbol(d['name'], node['var_type'])
                if d['init']:
                    it = self.infer_type(d['init'])
                    self.check_types(node['var_type'], it)
                    sym = self.find_symbol(d['name'])
                    if sym: sym['initialized'] = True

        elif t == 'FunctionDefinition':
            self.add_symbol(node['name'], 'function')
            old_scope, old_fn, old_ret = self.scope, self.current_function, self.return_type
            self.scope = f"function_{node['name']}"
            self.current_function = node['name']
            self.return_type = node['return_type']
            for p in node['parameters']:
                self.add_symbol(p['name'], p['type'])
                sym = self.find_symbol(p['name'])
                if sym: sym['initialized'] = True
            self.analyze(node['body'])
            self.scope, self.current_function, self.return_type = old_scope, old_fn, old_ret

        elif t == 'BlockStatement':
            for s in node['body']:
                self.analyze(s)

        elif t == 'IfStatement':
            self.infer_type(node['condition'])
            self.analyze(node['consequent'])
            self.analyze(node['alternate'])

        elif t in ('WhileStatement', 'ForStatement'):
            if t == 'ForStatement' and node['init']:
                if isinstance(node['init'], dict) and node['init'].get('type') == 'VariableDeclaration':
                    self.analyze(node['init'])
                else:
                    self.infer_type(node['init'])
            if node.get('condition'):
                self.infer_type(node['condition'])
            if t == 'ForStatement' and node.get('increment'):
                self.infer_type(node['increment'])
            self.loop_depth += 1
            self.analyze(node['body'])
            self.loop_depth -= 1

        elif t == 'ReturnStatement':
            if not self.current_function:
                self.errors.append("return вне функции")
            elif node['value']:
                rt = self.infer_type(node['value'])
                self.check_types(self.return_type, rt)

        elif t in ('BreakStatement', 'ContinueStatement'):
            if self.loop_depth == 0:
                self.errors.append(f"{t} вне цикла")

        elif t == 'ExpressionStatement':
            self.infer_type(node['expression'])

        elif t == 'CoutStatement':
            for expr in node['expressions']:
                self.infer_type(expr)

        elif t == 'CinStatement':
            for var in node['variables']:
                sym = self.find_symbol(var)
                if not sym:
                    self.errors.append(f"Использование необъявленной переменной '{var}' в cin")
                else:
                    # Потоковый ввод cin инициализирует переменную
                    sym['initialized'] = True

    def run(self, ast):
        self.analyze(ast)
        return self.errors, self.warnings


# ============ ГЕНЕРАТОР PYTHON КОДА ============
class PythonCodeGenerator:
    CONST_MAP = {'true': 'True', 'false': 'False', 'nullptr': 'None'}

    def __init__(self):
        self.lines = []
        self.level = 0

    def indent(self):
        return "    " * self.level

    def expr(self, e):
        if not e:
            return ""
        t = e['type']
        if t == 'Constant':
            return self.CONST_MAP.get(e['value'], e['value'])
        if t == 'Identifier':
            return e['name']
        if t == 'BinaryOperation':
            return f"({self.expr(e['left'])} {e['operator']} {self.expr(e['right'])})"
        if t == 'LogicalAnd':
            return f"({self.expr(e['left'])} and {self.expr(e['right'])})"
        if t == 'LogicalOr':
            return f"({self.expr(e['left'])} or {self.expr(e['right'])})"
        if t == 'UnaryOperation':
            op = e['operator']
            operand = self.expr(e['operand'])
            if op == '!':   return f"(not {operand})"
            if op == '++':  return f"({operand} + 1)"
            if op == '--':  return f"({operand} - 1)"
            return f"({op}{operand})"
        if t == 'AssignmentExpression':
            return f"{self.expr(e['left'])} {e.get('operator', '=')} {self.expr(e['right'])}"
        if t == 'FunctionCall':
            args = ', '.join(self.expr(a) for a in e['arguments'])
            name = 'print' if e['name'] == 'printf' else e['name']
            return f"{name}({args})"
        return ""

    def emit(self, line):
        self.lines.append(f"{self.indent()}{line}")

    def stmt(self, s):
        if not s:
            return
        t = s['type']

        if t == 'VariableDeclaration':
            for d in s['declarations']:
                value = self.expr(d['init']) if d['init'] else 'None'
                self.emit(f"{d['name']} = {value}")

        elif t == 'ExpressionStatement':
            self.emit(self.expr(s['expression']))

        elif t == 'IfStatement':
            self.emit(f"if {self.expr(s['condition'])}:")
            self.level += 1
            self.stmt(s['consequent'])
            self.level -= 1
            if s['alternate']:
                self.emit("else:")
                self.level += 1
                self.stmt(s['alternate'])
                self.level -= 1

        elif t == 'WhileStatement':
            self.emit(f"while {self.expr(s['condition'])}:")
            self.level += 1
            self.stmt(s['body'])
            self.level -= 1

        elif t == 'ForStatement':
            if s['init']:
                self.stmt(s['init']) if s['init'].get('type') == 'VariableDeclaration' \
                    else self.emit(self.expr(s['init']))
            cond = self.expr(s['condition']) if s['condition'] else "True"
            self.emit(f"while {cond}:")
            self.level += 1
            self.stmt(s['body'])
            if s['increment']:
                self.emit(self.expr(s['increment']))
            self.level -= 1

        elif t == 'ReturnStatement':
            self.emit(f"return {self.expr(s['value'])}" if s['value'] else "return")

        elif t == 'BreakStatement':
            self.emit("break")
        elif t == 'ContinueStatement':
            self.emit("continue")

        elif t == 'BlockStatement':
            for st in s['body']:
                self.stmt(st)

        elif t == 'FunctionDefinition':
            params = ', '.join(p['name'] for p in s['parameters'])
            self.emit(f"def {s['name']}({params}):")
            self.level += 1
            self.stmt(s['body'])
            self.level -= 1
            self.lines.append("")

        elif t == 'CoutStatement':
            # Обработка cout << a << b << endl;
            args = []
            has_endl = False
            for e in s['expressions']:
                if e['type'] == 'Constant' and e['value'] == 'endl':
                    has_endl = True
                else:
                    args.append(self.expr(e))

            args_str = ', '.join(args)
            if has_endl:
                # cout << a << endl; -> print(a)
                if args:
                    self.emit(f"print({args_str})")
                else:
                    self.emit("print()")
            else:
                # cout << a; -> print(a, end='')
                self.emit(f"print({args_str})")

        elif t == 'CinStatement':
            # cin >> a >> b; -> a = input(); b = input();
            for var in s['variables']:
                self.emit(f"{var} = input()")

    def generate(self, ast):
        for s in ast['body']:
            self.stmt(s)
        return '\n'.join(self.lines)


def translate_code(code, label_output):
    try:
        tokens = lexical_analysis(code)
    except SyntaxError as e:
        label_output['text'] += f"Лексическая ошибка: {e}\n"
        return 0
    try:
        ast = syntaxical_analysis(tokens)
    except SyntaxError as e:
        label_output['text'] += f"Синтаксическая ошибка: {e}\n"
        return 0

    sem = SemanticAnalyzer()
    errors, warnings = sem.run(ast)
    for e in errors: label_output['text'] += f"Семантическая ошибка: {e}\n"
    for w in warnings: label_output['text'] += f"Семантическое предупреждение: {w}\n"

    if not errors:
        gen = PythonCodeGenerator()
        code_py = gen.generate(ast)
        return code_py

# ============ MAIN ============
def main():
    window = tk.Tk()
    window.title("Транслятор C++ в Python")
    window.resizable(width=False, height=False)
    window.configure(bg="#f0f0f0")

    mono_font = font.Font(family="Consolas", size=10)
    ui_font = font.Font(family="Segoe UI", size=10)

    codes_frame = tk.Frame(window, bg="#f0f0f0")

    left_frame = tk.Frame(codes_frame, bg="#f0f0f0")
    left_frame.pack(side=tk.LEFT, padx=15, pady=15)

    tk.Label(left_frame, text="C++ код", bg="#f0f0f0", fg="#333333",
             font=ui_font, anchor="w").pack(fill=tk.X, pady=(0, 5))

    box_code_cpp = tk.Text(
        master=left_frame,
        width=50, height=20,
        font=mono_font,
        bg="#ffffff",
        fg="#1e1e1e",
        insertbackground="#0078d7",
        selectbackground="#cce4f7",
        relief="flat",
        borderwidth=0,
        highlightthickness=1,
        highlightbackground="#d0d0d0",
        highlightcolor="#0078d7",
        padx=8, pady=8,
        wrap=tk.NONE,
        undo=True,
    )
    box_code_cpp.pack(side=tk.LEFT)

    right_frame = tk.Frame(codes_frame, bg="#f0f0f0")
    right_frame.pack(side=tk.LEFT, padx=15, pady=15)

    tk.Label(right_frame, text="Python код", bg="#f0f0f0", fg="#333333",
             font=ui_font, anchor="w").pack(fill=tk.X, pady=(0, 5))

    box_code_py = tk.Text(
        master=right_frame,
        width=50, height=20,
        font=mono_font,
        foreground="#1e1e1e",
        background="#fafafa",
        insertbackground="#0078d7",
        selectbackground="#cce4f7",
        relief="flat",
        borderwidth=0,
        highlightthickness=1,
        highlightbackground="#d0d0d0",
        highlightcolor="#0078d7",
        padx=8, pady=8,
        wrap=tk.NONE,
        state='disabled',
    )
    box_code_py.pack(side=tk.LEFT)

    codes_frame.pack()

    def on_enter(e):
        button.config(bg="#006cbd")

    def on_leave(e):
        button.config(bg="#0078d7")

    button = tk.Button(
        text="Транслировать",
        width=20, height=2,
        font=ui_font,
        bg="#0078d7",
        fg="white",
        activebackground="#006cbd",
        activeforeground="white",
        relief="flat",
        borderwidth=0,
        cursor="hand2",
        command=lambda: handle_button_click(),
    )
    button.pack(pady=(5, 10))
    button.bind("<Enter>", on_enter)
    button.bind("<Leave>", on_leave)

    output_frame = tk.Frame(window, bg="#f0f0f0")
    output_frame.pack(fill=tk.X, padx=15, pady=(0, 15))

    tk.Label(output_frame, text="Вывод", bg="#f0f0f0", fg="#333333",
             font=ui_font, anchor="w").pack(fill=tk.X, pady=(0, 5))

    label_output = tk.Label(
        output_frame,
        text="",
        foreground="#d4d4d4",
        background="#1e1e1e",
        width=50, height=5,
        anchor=tk.NW,
        justify=tk.LEFT,
        font=mono_font,
        padx=10, pady=8,
        relief="flat",
    )
    label_output.pack(fill=tk.X)

    def handle_button_click():
        box_code_py.config(state="normal")
        box_code_py.delete("1.0", tk.END)
        box_code_py.config(state="disabled")
        label_output['text'] = ""
        code = box_code_cpp.get("1.0", tk.END)
        code_py = translate_code(code, label_output)
        if code_py != 0 and code_py is not None:
            box_code_py.config(state="normal")
            box_code_py.insert("end", code_py)
            box_code_py.config(state="disabled")

    window.mainloop()

if __name__ == "__main__":
    main()