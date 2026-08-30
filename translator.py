import re

def lexical_analysis(code):
    # определение шаблонов токенов
    patterns = {
        'KEYWORD': r'\b(alignas|alignof|and|and_eq|asm|auto|bitand|bitor|bool|break|case|catch|char|char8_t|'
                   r'char16_t|char32_t|class|compl|concept|const|consteval|constexpr|constinit|const_cast|'
                   r'continue|co_await|co_return|co_yield|decltype|default|delete|do|double|dynamic_cast|else|'
                   r'enum|explicit|export|extern|false|float|for|friend|goto|if|inline|int|long|mutable|namespace|'
                   r'new|noexcept|not|not_eq|nullptr|operator|or|or_eq|private|protected|public|register|'
                   r'reinterpret_cast|requires|return|short|signed|sizeof|static|static_assert|static_cast|struct|'
                   r'switch|template|this|thread_local|throw|true|try|typedef|typeid|typename|union|unsigned|using|'
                   r'virtual|void|volatile|wchar_t|while|xor|xor_eq)\b',  # зарезервированные слова
        'IDENTIFIER': r'\b[A-Za-z_][A-Za-z0-9_]*\b',  # имена переменных, функций и др.
        'CONSTANT': r'\b(0[xX][0-9a-fA-F]+|\d+[uUlLfF]?|\d+\.\d*[fF]?|\.\d+[fF]?)\b|"(?:\\.|[^"\\])*"|'
                    r'\'(\\.|[^\'\\])\'',  # константы, фиксированные значения
        'OPERATOR': r'(\+\+|\-\-|<<|>>|<=|>=|==|!=|\+\=|\-\=|\*\=|\/\=|\&\&|\|\||[+\-*/%=<>!&|^~])',  # символы операций
        'DELIMITER': r'[(){}\[\];,]'  # разделители
    }
    # токенизация строки
    tokens = []
    line_cnt = 1
    while code:
        match = None
        # игнорирование пробелов, переводов строк
        if code[0] in ' \t\n\r':
            if code[0] == '\n':
                line_cnt += 1
            code = code[1:]
            continue
        # игнорирование комментариев
        if code.startswith('//'):
            code = code[code.find('\n'):]
            continue
        if code.startswith('/*'):
            end_pos = code.find('*/')
            if end_pos == -1:
                break
            line_cnt += code[:end_pos].count('\n')
            code = code[end_pos + 2:]
            continue
        # поиск паттернов
        for token_type, pattern in patterns.items():
            match = re.match(pattern, code)
            if match:
                tokens.append((token_type, match.group(0), line_cnt))
                code = code[len(match.group(0)):]
                break
        if not match:
            raise SyntaxError(f"Неверный символ: {code[0]}")
    return tokens

def current_token(tokens, pos):
    if pos < len(tokens):
        return tokens[pos]
    return None

def eat(tokens, pos, expected_type=None, expected_value=None):
    token = current_token(tokens, pos)
    if not token:
        raise SyntaxError("Неожиданный конец ввода")
    if expected_type and token[0] != expected_type:
        raise SyntaxError(f"Ожидалось {expected_type}, получено {token[0]} в строке {token[2]}")
    if expected_value and token[1] != expected_value:
        raise SyntaxError(f"Ожидалось {expected_value}, получено {token[1]} в строке {token[2]}")
    return pos + 1, token

# ---------------функции парсинга выражений---------------
def parse_primary(tokens, pos):
    token = current_token(tokens, pos)
    if token[0] == 'IDENTIFIER':
        name = token[1]
        pos, _ = eat(tokens, pos, 'IDENTIFIER')
        # Проверка на вызов функции
        next_token = current_token(tokens, pos)
        if next_token and next_token[1] == '(':
            pos, _ = eat(tokens, pos, 'DELIMITER', '(')
            args = []
            while current_token(tokens, pos) and current_token(tokens, pos)[1] != ')':
                pos, arg = parse_assignment_or_expression(tokens, pos)
                args.append(arg)
                if current_token(tokens, pos) and current_token(tokens, pos)[1] == ',':
                    pos, _ = eat(tokens, pos, 'DELIMITER', ',')
            pos, _ = eat(tokens, pos, 'DELIMITER', ')')
            return pos, {"type": "FunctionCall", "name": name, "arguments": args}
        return pos, {"type": "Identifier", "name": name}
    elif token[0] == 'CONSTANT':
        value = token[1]
        pos, _ = eat(tokens, pos, 'CONSTANT')
        return pos, {"type": "Constant", "value": value}
    elif token[0] == 'DELIMITER' and token[1] == '(':
        pos, _ = eat(tokens, pos, 'DELIMITER', '(')
        pos, expr = parse_assignment_or_expression(tokens, pos)
        pos, _ = eat(tokens, pos, 'DELIMITER', ')')
        return pos, expr
    raise SyntaxError(f"Неожиданный токен: {token}")

def parse_unary(tokens, pos):
    token = current_token(tokens, pos)
    if token and token[1] in ['+', '-', '!', '~', '++', '--']:
        pos, op = eat(tokens, pos, 'OPERATOR')
        op = op[1]
        pos, operand = parse_unary(tokens, pos)
        return pos, {"type": "UnaryOperation", "operator": op, "operand": operand}
    return parse_primary(tokens, pos)

def parse_multiplicative(tokens, pos):
    pos, left = parse_unary(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] in ['*', '/', '%']:
            pos, op = eat(tokens, pos, 'OPERATOR')
            op = op[1]
            pos, right = parse_unary(tokens, pos)
            left = {"type": "BinaryOperation", "operator": op, "left": left, "right": right}
        else:
            break
    return pos, left

def parse_additive(tokens, pos):
    pos, left = parse_multiplicative(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] in ['+', '-']:
            pos, op = eat(tokens, pos, 'OPERATOR')
            op = op[1]
            pos, right = parse_multiplicative(tokens, pos)
            left = {"type": "BinaryOperation", "operator": op, "left": left, "right": right}
        else:
            break
    return pos, left

def parse_relational(tokens, pos):
    pos, left = parse_additive(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] in ['<', '>', '<=', '>=']:
            pos, op = eat(tokens, pos, 'OPERATOR')
            op = op[1]
            pos, right = parse_additive(tokens, pos)
            left = {"type": "BinaryOperation", "operator": op, "left": left, "right": right}
        else:
            break
    return pos, left

def parse_equality(tokens, pos):
    pos, left = parse_relational(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] in ['==', '!=']:
            pos, op = eat(tokens, pos, 'OPERATOR')
            op = op[1]
            pos, right = parse_relational(tokens, pos)
            left = {"type": "BinaryOperation", "operator": op, "left": left, "right": right}
        else:
            break
    return pos, left

def parse_logical_and(tokens, pos):
    pos, left = parse_equality(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] == '&&':
            pos, _ = eat(tokens, pos, 'OPERATOR', '&&')
            pos, right = parse_equality(tokens, pos)
            left = {"type": "LogicalAnd", "left": left, "right": right}
        else:
            break
    return pos, left

def parse_logical_or(tokens, pos):
    pos, left = parse_logical_and(tokens, pos)
    while True:
        token = current_token(tokens, pos)
        if token and token[1] == '||':
            pos, _ = eat(tokens, pos, 'OPERATOR', '||')
            pos, right = parse_logical_and(tokens, pos)
            left = {"type": "LogicalOr", "left": left, "right": right}
        else:
            break
    return pos, left
# ---------------конец функций парсинга выражений---------------

def parse_assignment_or_expression(tokens, pos):
    pos, left = parse_logical_or(tokens, pos)
    token = current_token(tokens, pos)
    if token and token[1] == '=':
        pos, _ = eat(tokens, pos, 'OPERATOR', '=')
        pos, right = parse_assignment_or_expression(tokens, pos)
        return pos, {"type": "AssignmentExpression", "left": left, "right": right}
    return pos, left

def parse_block(tokens, pos):
    pos, _ = eat(tokens, pos, 'DELIMITER', '{')
    body = []
    while current_token(tokens, pos) and current_token(tokens, pos)[1] != '}':
        pos, statement = parse_statement(tokens, pos)
        if statement:
            body.append(statement)
    pos, _ = eat(tokens, pos, 'DELIMITER', '}')
    return pos, {"type": "BlockStatement", "body": body}

def parse_declaration(tokens, pos):
    pos, var_type = eat(tokens, pos, 'KEYWORD')
    var_type = var_type[1]
    declarations = []
    while True:  # проходим несколько раз на случай множественного объявления
        pos, var_name = eat(tokens, pos, 'IDENTIFIER')
        var_name = var_name[1]
        init_value = None
        token = current_token(tokens, pos)
        if token and token[1] == '=':
            pos, _ = eat(tokens, pos, 'OPERATOR', '=')
            pos, init_value = parse_assignment_or_expression(tokens, pos)
        declarations.append({
            "name": var_name,
            "init": init_value
        })
        token = current_token(tokens, pos)
        if token and token[1] == ',':
            pos, _ = eat(tokens, pos, 'DELIMITER', ',')
            continue
        else:
            break
    pos, _ = eat(tokens, pos, 'DELIMITER', ';')
    return pos, {"type": "VariableDeclaration", "var_type": var_type, "declarations": declarations}

def parse_function_call_statement(tokens, pos, func_name):
    pos, _ = eat(tokens, pos, 'DELIMITER', '(')
    args = []
    while current_token(tokens, pos) and current_token(tokens, pos)[1] != ')':
        pos, arg = parse_assignment_or_expression(tokens, pos)
        args.append(arg)
        if current_token(tokens, pos) and current_token(tokens, pos)[1] == ',':
            pos, _ = eat(tokens, pos, 'DELIMITER', ',')
    pos, _ = eat(tokens, pos, 'DELIMITER', ')')
    pos, _ = eat(tokens, pos, 'DELIMITER', ';')
    return pos, {"type": "FunctionCall", "name": func_name, "arguments": args}

def parse_assignment_or_function_call(tokens, pos):
    pos, identifier = eat(tokens, pos, 'IDENTIFIER')
    identifier_name = identifier[1]
    token = current_token(tokens, pos)
    if token and token[1] == '(':
        # вызов функции
        return parse_function_call_statement(tokens, pos, identifier_name)
    elif token and token[1] == '=':
        # присваивание
        pos, _ = eat(tokens, pos, 'OPERATOR', '=')
        pos, expr = parse_assignment_or_expression(tokens, pos)
        pos, _ = eat(tokens, pos, 'DELIMITER', ';')
        return pos, {"type": "Assignment", "left": identifier_name, "right": expr}
    else:
        # выражение
        pos, expr = parse_assignment_or_expression(tokens, pos)
        pos, _ = eat(tokens, pos, 'DELIMITER', ';')
        return pos, {"type": "ExpressionStatement", "expression": expr}

def parse_if_statement(tokens, pos):
    pos, _ = eat(tokens, pos, 'KEYWORD', 'if')
    pos, _ = eat(tokens, pos, 'DELIMITER', '(')
    pos, condition = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ')')
    pos, consequent = parse_statement(tokens, pos)
    alternate = None
    token = current_token(tokens, pos)
    if token and token[1] == 'else':
        pos, _ = eat(tokens, pos, 'KEYWORD', 'else')
        pos, alternate = parse_statement(tokens, pos)
    return pos, {"type": "IfStatement", "condition": condition, "consequent": consequent, "alternate": alternate}

def parse_while_statement(tokens, pos):
    pos, _ = eat(tokens, pos, 'KEYWORD', 'while')
    pos, _ = eat(tokens, pos, 'DELIMITER', '(')
    pos, condition = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ')')
    pos, body = parse_statement(tokens, pos)
    return pos, {"type": "WhileStatement", "condition": condition, "body": body}

def parse_for_statement(tokens, pos):
    pos, _ = eat(tokens, pos, 'KEYWORD', 'for')
    pos, _ = eat(tokens, pos, 'DELIMITER', '(')
    # инициализация
    init = None
    token = current_token(tokens, pos)
    if not (token and token[1] == ';'):
        pos, init = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ';')
    # условие
    condition = None
    token = current_token(tokens, pos)
    if not (token and token[1] == ';'):
        pos, condition = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ';')
    # инкремент
    increment = None
    token = current_token(tokens, pos)
    if not (token and token[1] == ')'):
        pos, increment = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ')')
    pos, body = parse_statement(tokens, pos)
    return pos, {"type": "ForStatement", "init": init, "condition": condition, "increment": increment, "body": body}

def parse_return_statement(tokens, pos):
    pos, _ = eat(tokens, pos, 'KEYWORD', 'return')
    value = None
    token = current_token(tokens, pos)
    if token and token[1] != ';':
        pos, value = parse_assignment_or_expression(tokens, pos)
    pos, _ = eat(tokens, pos, 'DELIMITER', ';')
    return pos, {"type": "ReturnStatement", "value": value}

def parse_function_definition(tokens, pos):
    pos, return_type = eat(tokens, pos, 'KEYWORD')
    return_type = return_type[1]
    pos, func_name = eat(tokens, pos, 'IDENTIFIER')
    func_name = func_name[1]
    pos, _ = eat(tokens, pos, 'DELIMITER', '(')
    parameters = []
    while current_token(tokens, pos) and current_token(tokens, pos)[1] != ')':
        pos, param_type = eat(tokens, pos, 'KEYWORD')
        pos, param_name = eat(tokens, pos, 'IDENTIFIER')
        parameters.append({
            "type": param_type[1],
            "name": param_name[1]
        })
        if current_token(tokens, pos) and current_token(tokens, pos)[1] == ',':
            pos, _ = eat(tokens, pos, 'DELIMITER', ',')
    pos, _ = eat(tokens, pos, 'DELIMITER', ')')
    pos, body = parse_block(tokens, pos)
    return pos, {
        "type": "FunctionDefinition",
        "return_type": return_type,
        "name": func_name,
        "parameters": parameters,
        "body": body
    }

def parse_statement(tokens, pos):
    token = current_token(tokens, pos)
    if not token:
        return pos, None
    # пробуем найти объявление функции заранее
    saved_pos = pos
    try:
        next_token = current_token(tokens, saved_pos + 1) if saved_pos + 1 < len(tokens) else None
        after_next_token = current_token(tokens, saved_pos + 2) if saved_pos + 2 < len(tokens) else None
        if (token[0] == 'KEYWORD' and token[1] not in ['if', 'while', 'for', 'return', 'break', 'continue'] and
                next_token and next_token[0] == 'IDENTIFIER' and
                after_next_token and after_next_token[0] == 'DELIMITER' and after_next_token[1] == '('):
            return parse_function_definition(tokens, pos)
    except:
        pos = saved_pos
        token = current_token(tokens, pos)
    if token[0] == 'KEYWORD':
        if token[1] in ['int', 'float', 'double', 'char', 'bool', 'void', 'auto']:
            return parse_declaration(tokens, pos)  # объявление переменной
        elif token[1] == 'if':
            return parse_if_statement(tokens, pos)  # условный оператор
        elif token[1] == 'while':
            return parse_while_statement(tokens, pos)  # цикл while
        elif token[1] == 'for':
            return parse_for_statement(tokens, pos)  # цикл for
        elif token[1] == 'return':
            return parse_return_statement(tokens, pos)  # return
        elif token[1] == 'break':
            pos, _ = eat(tokens, pos, 'KEYWORD', 'break')
            pos, _ = eat(tokens, pos, 'DELIMITER', ';')
            return pos, {"type": "BreakStatement"}
        elif token[1] == 'continue':
            pos, _ = eat(tokens, pos, 'KEYWORD', 'continue')
            pos, _ = eat(tokens, pos, 'DELIMITER', ';')
            return pos, {"type": "ContinueStatement"}
    elif token[0] == 'IDENTIFIER':
        return parse_assignment_or_function_call(tokens, pos)  # название переменной или функции
    elif token[0] == 'DELIMITER' and token[1] == '{':
        return parse_block(tokens, pos)  # внутренний блок чего-либо
    elif token[0] == 'DELIMITER' and token[1] == ';':
        pos, _ = eat(tokens, pos, 'DELIMITER', ';')
        return pos, {"type": "EmptyStatement"}  # конец строки
    else:
        pos, expr = parse_assignment_or_expression(tokens, pos)
        pos, _ = eat(tokens, pos, 'DELIMITER', ';')
        return pos, {"type": "ExpressionStatement", "expression": expr}  # выражение

def syntaxical_analysis(tokens):
    ast = {"type": "Program", "body": []}
    pos = 0
    while pos < len(tokens):
        pos, node = parse_statement(tokens, pos)
        if node:
            ast["body"].append(node)
    return ast

# ---------------СЕМАНТИЧЕСКИЙ АНАЛИЗАТОР---------------
class Symbol:
    def __init__(self, name, symbol_type, scope, line):
        self.name = name
        self.type = symbol_type
        self.scope = scope
        self.line = line
        self.initialized = False

class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = []
        self.current_scope = "global"
        self.errors = []
        self.warnings = []
        self.current_function = None
        self.function_return_type = None
        self.loop_depth = 0

    def add_symbol(self, name, symbol_type, line):
        for symbol in self.symbol_table:
            if symbol.name == name and symbol.scope == self.current_scope:
                self.errors.append(
                    f"Строка {line}: Ошибка - повторное объявление символа '{name}' в области '{self.current_scope}'")
                return False
        symbol = Symbol(name, symbol_type, self.current_scope, line)
        if symbol_type == 'function':
            symbol.initialized = True
        self.symbol_table.append(symbol)
        return True

    def get_symbol(self, name):
        for symbol in reversed(self.symbol_table):
            if symbol.name == name:
                return symbol
        return None

    def check_type_compatibility(self, expected_type, actual_type, line):
        if expected_type == actual_type:
            return True
        numeric_types = ['int', 'float', 'double', 'char']
        if expected_type in numeric_types and actual_type in numeric_types:
            self.warnings.append(
                f"Строка {line}: Предупреждение - возможная потеря точности при преобразовании '{actual_type}' в '{expected_type}'")
            return True
        return False

    def analyze_expression(self, expr):
        if not expr:
            return "void"
        if expr['type'] == 'Constant':
            value = expr['value']
            if value.isdigit():
                return "int"
            elif '.' in value:
                return "float"
            elif value.startswith('"'):
                return "string"
            elif value.startswith("'"):
                return "char"
            return "unknown"
        elif expr['type'] == 'Identifier':
            symbol = self.get_symbol(expr['name'])
            if not symbol:
                self.errors.append(
                    f"Строка {expr.get('line', '?')}: Ошибка - необъявленный идентификатор '{expr['name']}'")
                return "unknown"
            return symbol.type
        elif expr['type'] == 'BinaryOperation':
            left_type = self.analyze_expression(expr['left'])
            right_type = self.analyze_expression(expr['right'])
            if expr['operator'] in ['=', '+=', '-=', '*=', '/=']:
                if expr['operator'] == '=':
                    return left_type
                return left_type
            elif expr['operator'] in ['+', '-', '*', '/', '%']:
                if left_type in ['int', 'float', 'double'] and right_type in ['int', 'float', 'double']:
                    if 'float' in [left_type, right_type] or 'double' in [left_type, right_type]:
                        return "float"
                    return "int"
            elif expr['operator'] in ['<', '>', '<=', '>=', '==', '!=']:
                return "bool"
            elif expr['operator'] in ['&&', '||']:
                return "bool"
            self.errors.append(
                f"Строка {expr.get('line', '?')}: Ошибка - несовместимые типы для оператора '{expr['operator']}'")
            return "unknown"
        elif expr['type'] == 'UnaryOperation':
            operand_type = self.analyze_expression(expr['operand'])
            if expr['operator'] in ['++', '--']:
                if operand_type in ['int', 'float', 'double', 'char']:
                    return operand_type
            return operand_type
        elif expr['type'] == 'FunctionCall':
            func_symbol = self.get_symbol(expr['name'])
            if not func_symbol:
                self.errors.append(
                    f"Строка {expr.get('line', '?')}: Ошибка - вызов необъявленной функции '{expr['name']}'")
            return "int"
        return "unknown"

    def analyze_statement(self, stmt):
        if not stmt:
            return
        if stmt['type'] == 'VariableDeclaration':
            for decl in stmt['declarations']:
                var_type = stmt['var_type']
                var_name = decl['name']
                self.add_symbol(var_name, var_type, stmt.get('line', 0))
                if decl['init']:
                    init_type = self.analyze_expression(decl['init'])
                    if not self.check_type_compatibility(var_type, init_type, stmt.get('line', 0)):
                        self.errors.append(
                            f"Строка {stmt.get('line', 0)}: Ошибка - несовместимые типы при инициализации '{var_name}' ({var_type} vs {init_type})")
                    symbol = self.get_symbol(var_name)
                    if symbol:
                        symbol.initialized = True
        elif stmt['type'] == 'Assignment':
            symbol = self.get_symbol(stmt['left'])
            if not symbol:
                self.errors.append(
                    f"Строка {stmt.get('line', 0)}: Ошибка - присвоение необъявленной переменной '{stmt['left']}'")
            else:
                right_type = self.analyze_expression(stmt['right'])
                if not self.check_type_compatibility(symbol.type, right_type, stmt.get('line', 0)):
                    self.errors.append(
                        f"Строка {stmt.get('line', 0)}: Ошибка - несовместимые типы при присвоении '{stmt['left']}'")
                symbol.initialized = True
        elif stmt['type'] == 'IfStatement':
            cond_type = self.analyze_expression(stmt['condition'])
            if cond_type not in ['int', 'float', 'double', 'bool']:
                self.errors.append(
                    f"Строка {stmt.get('line', 0)}: Ошибка - условие if должно иметь логический или числовой тип")
            if stmt['consequent']:
                old_scope = self.current_scope
                self.current_scope = f"{self.current_scope}_if"
                self.analyze_statement(stmt['consequent'])
                self.current_scope = old_scope
            if stmt['alternate']:
                old_scope = self.current_scope
                self.current_scope = f"{self.current_scope}_else"
                self.analyze_statement(stmt['alternate'])
                self.current_scope = old_scope
        elif stmt['type'] == 'WhileStatement':
            cond_type = self.analyze_expression(stmt['condition'])
            if cond_type not in ['int', 'float', 'double', 'bool']:
                self.errors.append(
                    f"Строка {stmt.get('line', 0)}: Ошибка - условие while должно иметь логический или числовой тип")
            self.loop_depth += 1
            if stmt['body']:
                old_scope = self.current_scope
                self.current_scope = f"{self.current_scope}_while"
                self.analyze_statement(stmt['body'])
                self.current_scope = old_scope
            self.loop_depth -= 1
        elif stmt['type'] == 'ForStatement':
            if stmt['init']:
                self.analyze_statement(stmt['init'])
            if stmt['condition']:
                cond_type = self.analyze_expression(stmt['condition'])
                if cond_type not in ['int', 'float', 'double', 'bool']:
                    self.errors.append(
                        f"Строка {stmt.get('line', 0)}: Ошибка - условие for должно иметь логический или числовой тип")
            if stmt['increment']:
                self.analyze_expression(stmt['increment'])
            self.loop_depth += 1
            if stmt['body']:
                old_scope = self.current_scope
                self.current_scope = f"{self.current_scope}_for"
                self.analyze_statement(stmt['body'])
                self.current_scope = old_scope
            self.loop_depth -= 1
        elif stmt['type'] == 'ReturnStatement':
            if not self.current_function:
                self.errors.append(f"Строка {stmt.get('line', 0)}: Ошибка - return вне функции")
                return
            if stmt['value']:
                return_type = self.analyze_expression(stmt['value'])
                if not self.check_type_compatibility(self.function_return_type, return_type, stmt.get('line', 0)):
                    self.errors.append(
                        f"Строка {stmt.get('line', 0)}: Ошибка - возвращаемый тип функции {self.current_function} должен быть {self.function_return_type}, получен {return_type}")
            elif self.function_return_type != 'void':
                self.errors.append(
                    f"Строка {stmt.get('line', 0)}: Ошибка - функция {self.current_function} должна возвращать {self.function_return_type}")
        elif stmt['type'] == 'BreakStatement':
            if self.loop_depth == 0:
                self.errors.append(f"Строка {stmt.get('line', 0)}: Ошибка - break вне цикла")
        elif stmt['type'] == 'ContinueStatement':
            if self.loop_depth == 0:
                self.errors.append(f"Строка {stmt.get('line', 0)}: Ошибка - continue вне цикла")
        elif stmt['type'] == 'BlockStatement':
            old_scope = self.current_scope
            self.current_scope = f"{self.current_scope}_block"
            for statement in stmt['body']:
                self.analyze_statement(statement)
            self.current_scope = old_scope
        elif stmt['type'] == 'FunctionDefinition':
            self.add_symbol(stmt['name'], 'function', stmt.get('line', 0))
            old_function = self.current_function
            old_return_type = self.function_return_type
            old_scope = self.current_scope
            self.current_function = stmt['name']
            self.function_return_type = stmt['return_type']
            self.current_scope = f"function_{stmt['name']}"
            for param in stmt['parameters']:
                self.add_symbol(param['name'], param['type'], stmt.get('line', 0))
                param_symbol = self.get_symbol(param['name'])
                if param_symbol:
                    param_symbol.initialized = True
            self.analyze_statement(stmt['body'])
            self.current_function = old_function
            self.function_return_type = old_return_type
            self.current_scope = old_scope
        elif stmt['type'] == 'ExpressionStatement':
            self.analyze_expression(stmt['expression'])

    def analyze(self, ast):
        # Функция анализа программы
        for stmt in ast['body']:
            self.analyze_statement(stmt)
        for symbol in self.symbol_table:
            # Пропускаем функции при проверке инициализации
            if not symbol.initialized and symbol.scope == 'global' and symbol.type != 'function':
                self.warnings.append(
                    f"Строка {symbol.line}: Предупреждение - глобальная переменная '{symbol.name}' не инициализирована")
            # Проверка для локальных переменных
            elif not symbol.initialized and symbol.scope != 'global' and symbol.type not in ['function', 'void']:
                self.warnings.append(
                    f"Строка {symbol.line}: Предупреждение - переменная '{symbol.name}' объявлена, но не инициализирована")
        return self.errors, self.warnings

    def print_symbol_table(self):
        print("-" * 80)
        print(f"{'Имя':<20} {'Тип':<15} {'Область видимости':<30} {'Инициализирована':<15}")
        print("-" * 80)
        for symbol in self.symbol_table:
            if symbol.type == 'function':
                init_status = "N/A"
            else:
                init_status = str(symbol.initialized)
            print(f"{symbol.name:<20} {symbol.type:<15} {symbol.scope:<30} {init_status:<15}")
        print("-" * 80)
        print(f"Всего символов: {len(self.symbol_table)}")

# ---------------ГЕНЕРАТОР C++ КОДА---------------
class CppCodeGenerator:
    def __init__(self):
        self.output = []
        self.indent_level = 0
        self.temp_var_counter = 0

    def indent(self):
        return "    " * self.indent_level

    def generate_temp_var(self):
        self.temp_var_counter += 1
        return f"__temp_{self.temp_var_counter}"

    def generate_expression(self, expr):
        if expr['type'] == 'Constant':
            return expr['value']
        elif expr['type'] == 'Identifier':
            return expr['name']
        elif expr['type'] == 'BinaryOperation':
            left = self.generate_expression(expr['left'])
            right = self.generate_expression(expr['right'])
            return f"({left} {expr['operator']} {right})"
        elif expr['type'] == 'UnaryOperation':
            operand = self.generate_expression(expr['operand'])
            return f"({expr['operator']}{operand})"
        elif expr['type'] == 'AssignmentExpression':
            left = self.generate_expression(expr['left'])
            right = self.generate_expression(expr['right'])
            return f"({left} = {right})"
        elif expr['type'] == 'FunctionCall':
            args = ', '.join([self.generate_expression(arg) for arg in expr['arguments']])
            return f"{expr['name']}({args})"
        elif expr['type'] == 'LogicalAnd':
            left = self.generate_expression(expr['left'])
            right = self.generate_expression(expr['right'])
            return f"({left} && {right})"
        elif expr['type'] == 'LogicalOr':
            left = self.generate_expression(expr['left'])
            right = self.generate_expression(expr['right'])
            return f"({left} || {right})"
        return ""

    def generate_statement(self, stmt):
        if stmt['type'] == 'VariableDeclaration':
            for decl in stmt['declarations']:
                init = ""
                if decl['init']:
                    init = f" = {self.generate_expression(decl['init'])}"
                self.output.append(f"{self.indent()}{stmt['var_type']} {decl['name']}{init};")
        elif stmt['type'] == 'Assignment':
            right = self.generate_expression(stmt['right'])
            self.output.append(f"{self.indent()}{stmt['left']} = {right};")
        elif stmt['type'] == 'IfStatement':
            condition = self.generate_expression(stmt['condition'])
            self.output.append(f"{self.indent()}if ({condition})")
            self.indent_level += 1
            self.generate_statement(stmt['consequent'])
            self.indent_level -= 1
            if stmt['alternate']:
                if stmt['alternate']['type'] == 'BlockStatement':
                    self.output.append(f"{self.indent()}else")
                    self.indent_level += 1
                    self.generate_statement(stmt['alternate'])
                    self.indent_level -= 1
                else:
                    self.output.append(f"{self.indent()}else")
                    self.indent_level += 1
                    self.generate_statement(stmt['alternate'])
                    self.indent_level -= 1
        elif stmt['type'] == 'WhileStatement':
            condition = self.generate_expression(stmt['condition'])
            self.output.append(f"{self.indent()}while ({condition})")
            self.indent_level += 1
            self.generate_statement(stmt['body'])
            self.indent_level -= 1
        elif stmt['type'] == 'ForStatement':
            init = ""
            condition = ""
            increment = ""
            if stmt['init']:
                if isinstance(stmt['init'], dict):
                    if stmt['init']['type'] == 'Assignment':
                        init = f"{stmt['init']['left']} = {self.generate_expression(stmt['init']['right'])}"
                    elif stmt['init']['type'] == 'VariableDeclaration':
                        init = f"{stmt['init']['var_type']} {stmt['init']['declarations'][0]['name']}"
                        if stmt['init']['declarations'][0]['init']:
                            init += f" = {self.generate_expression(stmt['init']['declarations'][0]['init'])}"
            if stmt['condition']:
                condition = self.generate_expression(stmt['condition'])
            if stmt['increment']:
                increment = self.generate_expression(stmt['increment'])
            self.output.append(f"{self.indent()}for ({init}; {condition}; {increment})")
            self.indent_level += 1
            self.generate_statement(stmt['body'])
            self.indent_level -= 1
        elif stmt['type'] == 'ReturnStatement':
            if stmt['value']:
                value = self.generate_expression(stmt['value'])
                self.output.append(f"{self.indent()}return {value};")
            else:
                self.output.append(f"{self.indent()}return;")
        elif stmt['type'] == 'BreakStatement':
            self.output.append(f"{self.indent()}break;")
        elif stmt['type'] == 'ContinueStatement':
            self.output.append(f"{self.indent()}continue;")
        elif stmt['type'] == 'BlockStatement':
            self.output.append(f"{self.indent()}{{")
            self.indent_level += 1
            for statement in stmt['body']:
                self.generate_statement(statement)
            self.indent_level -= 1
            self.output.append(f"{self.indent()}}}")
        elif stmt['type'] == 'FunctionDefinition':
            params = ', '.join([f"{p['type']} {p['name']}" for p in stmt['parameters']])
            self.output.append(f"{stmt['return_type']} {stmt['name']}({params})")
            self.indent_level += 1
            self.generate_statement(stmt['body'])
            self.indent_level -= 1
            self.output.append("")
        elif stmt['type'] == 'ExpressionStatement':
            expr = self.generate_expression(stmt['expression'])
            self.output.append(f"{self.indent()}{expr};")
        elif stmt['type'] == 'EmptyStatement':
            self.output.append(f"{self.indent()};")
        elif stmt['type'] == 'FunctionCall':
            args = ', '.join([self.generate_expression(arg) for arg in stmt['arguments']])
            self.output.append(f"{self.indent()}{stmt['name']}({args});")

    def generate(self, ast):
        # Главная функция генерации кода
        self.output = []
        self.indent_level = 0
        # Добавляем заголовочные файлы и using namespace
        self.output.append("#include <iostream>")
        self.output.append("")
        # Генерируем код для всех узлов AST
        for stmt in ast['body']:
            self.generate_statement(stmt)
            if stmt['type'] != 'FunctionDefinition':
                self.output.append("")
        return '\n'.join(self.output)

def print_ast(ast, indent=0):
    if isinstance(ast, dict):
        print("  " * indent + f"{ast.get('type', 'Node')}:")
        for key, value in ast.items():
            if key == 'type':
                continue
            print("  " * (indent + 1) + f"{key}:")
            if isinstance(value, list):
                for item in value:
                    print_ast(item, indent + 2)
            else:
                print_ast(value, indent + 2)
    elif isinstance(ast, list):
        for item in ast:
            print_ast(item, indent)
    else:
        print("  " * indent + str(ast))

def main():
    with open('code.cpp', 'r', encoding='utf-8') as f:
        code = f.read()
    print("=" * 80)
    print("ЛЕКСИЧЕСКИЙ АНАЛИЗ")
    print("=" * 80)
    try:
        code_tokens = lexical_analysis(code)
        print("-" * 60)
        print(f"{'Тип':<20} {'Значение':<20} {'Номер строки'}")
        print("-" * 60)
        for ttype, value, line in code_tokens:
            print(f"{ttype:<20} {value:<20} {line}")
        print("-" * 60)
        print(f"Всего токенов: {len(code_tokens)}")
    except SyntaxError as e:
        print(f"Ошибка лексики: {e}")
        return

    print("\n" + "=" * 80)
    print("СИНТАКСИЧЕСКИЙ АНАЛИЗ")
    print("=" * 80)
    try:
        code_ast = syntaxical_analysis(code_tokens)
        print("\nАбстрактное синтаксическое дерево:")
        print_ast(code_ast)
    except SyntaxError as e:
        print(f"Ошибка синтаксиса: {e}")
        return

    print("\n" + "=" * 80)
    print("СЕМАНТИЧЕСКИЙ АНАЛИЗ")
    print("=" * 80)
    semantic_analyzer = SemanticAnalyzer()
    errors, warnings = semantic_analyzer.analyze(code_ast)
    print("Таблица символов:")
    semantic_analyzer.print_symbol_table()
    if errors:
        print("Ошибки:")
        for error in errors:
            print(f"  {error}")
    if warnings:
        print("Предупреждения:")
        for warning in warnings:
            print(f"  {warning}")
    if not errors and not warnings:
        print("Семантический анализ завершен успешно. Ошибок и предупреждений не обнаружено.")
    elif not errors:
        print("Семантический анализ завершен с предупреждениями.")
    else:
        print(f"Семантический анализ завершен с ошибками.")

    print("\n" + "=" * 80)
    print("ГЕНЕРАЦИЯ C++ КОДА")
    print("=" * 80)
    if not errors:
        try:
            generator = CppCodeGenerator()
            generated_code = generator.generate(code_ast)
            print("Сгенерированный C++ код:")
            print(generated_code)
            with open('generated_code.cpp', 'w', encoding='utf-8') as f:
                f.write(generated_code)
            print("Код сохранен в файл 'generated_code.cpp'")
        except Exception as e:
            print(f"Ошибка при генерации кода: {e}")
    else:
        print("Генерация кода пропущена из-за наличия семантических ошибок.")

if __name__ == "__main__":
    main()