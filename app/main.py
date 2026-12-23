import sys
import time

class CompileError(Exception):
    pass

class ReturnValue(Exception):
    pass

class LoxFunction:
    def __init__(self, name, params, body):
        self.name = name
        self.params = params
        self.body = body

class Token:
    def __init__(self, token_type, token_value, token_line):
        self.token_type = token_type
        self.token_value = token_value
        self.token_line = token_line

def main():
    scan_errors = []
    label_dictionary = {
        "(":"LEFT_PAREN",
        ")":"RIGHT_PAREN",
        "{":"LEFT_BRACE",
        "}":"RIGHT_BRACE",
        ",":"COMMA",
        ";":"SEMICOLON",
        "+":"PLUS",
        "-":"MINUS",
        "*":"STAR",
        "/":"SLASH",
        "=":"EQUAL",
        ">":"GREATER",
        "<":"LESS",
        "!":"BANG",
        "==":"EQUAL_EQUAL",
        "!=":"BANG_EQUAL",
        "<=":"LESS_EQUAL",
        ">=":"GREATER_EQUAL",
        ".":"DOT"
    }
    language_keywords = ["and", "class", "else", "false", "for", "fun", "if", "nil", "or", "print", "return", "super", "this", "true", "var", "while"]
    levels = [["EQUAL"], ["OR"], ["AND"], ["EQUAL_EQUAL", "BANG_EQUAL"], ["GREATER", "LESS", "GREATER_EQUAL", "LESS_EQUAL"], ["PLUS", "MINUS"], ["STAR", "SLASH"]]
    operator_labels = ["OR", "AND", "GREATER", "LESS", "PLUS", "MINUS", "STAR", "SLASH", "BANG", "EQUAL_EQUAL", "BANG_EQUAL", "GREATER_EQUAL", "LESS_EQUAL", "EQUAL"]

    scoped_variables = [{}]
    scoped_variables[0]["clock"] = LoxFunction("clock", [], lambda: float(int(time.time())))

    def label(word, line = 0):
        word_type = "IDENTIFIER"
        if word in label_dictionary:
            word_type = label_dictionary[word]
        elif word[0].isdigit():
            word_type = "NUMBER"
        elif word in language_keywords:
            word_type = word.upper()
        elif word[0] == '"':
            word_type = "STRING"

        return Token(word_type, word, line)

    def check_scan_errors():
        for message in scan_errors:
            print(message, file=sys.stderr)
        if scan_errors:
            sys.exit(65)

    def scan(text):
        tokens = []
        line = 1
        i = 0
        while i < len(text):
            character = text[i]

            if character in "!=<>/":
                next_char = text[i + 1] if i + 1 < len(text) else None
                if character in "!=<>" and next_char == "=":
                    tokens.append(label((character + next_char), line))
                    i += 2
                    continue
                elif character == "/" and next_char == "/":
                    while i < len(text) and text[i] != "\n":
                        i += 1
                    continue

            if character in " \t\r":
                i += 1
            elif character == "\n":
                line += 1
                i += 1
            elif character in label_dictionary:
                tokens.append(label(character, line))
                i += 1
            elif character == '"':
                start = i
                i += 1
                while i < len(text) and text[i] != '"':
                    if text[i] == '\n':
                        line += 1
                    i += 1
                if i == len(text):
                    scan_errors.append(f"[line {line}] Error: Unterminated string.")
                else:
                    i += 1
                    tokens.append(label(text[start:i], line))
            elif character.isdigit():
                start = i
                while i < len(text) and (text[i].isdigit() or (text[i] == '.' and '.' not in text[start:i] and i + 1 < len(text) and text[i + 1].isdigit())):
                    i += 1
                tokens.append(label(text[start:i], line))
            elif (character == "_" or (character.isascii() and character.isalpha())):
                start = i
                while i < len(text) and ((text[i].isascii() and text[i].isalnum()) or text[i] == "_"):
                    i += 1
                tokens.append(label(text[start:i], line))

            else:
                scan_errors.append(f"[line {line}] Error: Unexpected character: {character}")
                i += 1
        return tokens

    def check_function(statement):
        index = 2
        if index >= len(statement) or not isinstance(statement[index], Token) or statement[index].token_type != "LEFT_PAREN":
            raise CompileError(f"[line {statement[0].token_line}] Error at '{statement[1].token_value}': Expect '(' after function name.")
        index += 1
        if index < len(statement) and isinstance(statement[index], Token) and statement[index].token_type == "RIGHT_PAREN":
            index += 1
        else:
            while True:
                token = statement[index] if index < len(statement) else None
                if not isinstance(token, Token) or token.token_type != "IDENTIFIER":
                    raise CompileError(f"[line {statement[0].token_line}] Error at '{token.token_value if isinstance(token, Token) else '{'}': Expect parameter name.")
                index += 1
                token = statement[index] if index < len(statement) else None
                if isinstance(token, Token) and token.token_type == "COMMA":
                    index += 1
                elif isinstance(token, Token) and token.token_type == "RIGHT_PAREN":
                    index += 1
                    break
                else:
                    raise CompileError(f"[line {statement[0].token_line}] Error at '{token.token_value if isinstance(token, Token) else '{'}': Expect ')' after parameters.")
        if index >= len(statement) or not isinstance(statement[index], list):
            token = statement[index] if index < len(statement) else statement[-1]
            raise CompileError(f"[line {token.token_line}] Error at '{token.token_value}': Expect '{{' before function body.")

    def parse(tokens):
        block = []
        statement = []
        sub_block = []
        sub_block_open_counter = 0
        parens_depth = 0
        for token in tokens:
            if sub_block_open_counter > 0:
                if sub_block_open_counter != 1 or token.token_type != "RIGHT_BRACE":
                    sub_block.append(token)
                if token.token_type == "LEFT_BRACE":
                    sub_block_open_counter +=1
                elif token.token_type == "RIGHT_BRACE":
                    sub_block_open_counter -=1
                    if sub_block_open_counter == 0:
                        statement.append(parse(sub_block))
                        if isinstance(statement[0], Token) and statement[0].token_type == "FUN":
                            check_function(statement)
                        block.append(statement)
                        statement = []
                        sub_block = []
            else:
                match token.token_type:
                    case "SEMICOLON":
                        if parens_depth > 0:
                            if statement[0].token_type != "FOR" or parens_depth > 1:
                                previous = statement[-1]
                                if previous.token_type in ("LEFT_PAREN", "COMMA") or previous.token_type in operator_labels:
                                    message = "Expect expression."
                                else:
                                    depth = 0
                                    for index in range(len(statement) - 1, -1, -1):
                                        if statement[index].token_type == "RIGHT_PAREN":
                                            depth += 1
                                        elif statement[index].token_type == "LEFT_PAREN":
                                            if depth == 0:
                                                break
                                            depth -= 1
                                    if index > 0 and statement[index - 1].token_type in ("IDENTIFIER", "RIGHT_PAREN"):
                                        message = "Expect ')' after arguments."
                                    else:
                                        message = "Expect ')' after expression."
                                raise CompileError(f"[line {token.token_line}] Error at ';': {message}")
                            statement.append(token)
                        else:
                            if not statement:
                                raise CompileError(f"Expect expression.", token.token_line)
                            if isinstance(statement[0], Token) and statement[0].token_type == "FUN":
                                check_function(statement)
                            block.append(statement)
                            statement = []
                    case "LEFT_PAREN":
                        parens_depth += 1
                        statement.append(token)
                    case "RIGHT_PAREN":
                        parens_depth -= 1
                        if parens_depth < 0:
                            if statement and isinstance(statement[0], Token) and statement[0].token_type == "PRINT":
                                message = "Expect ';' after value."
                            elif statement and isinstance(statement[0], Token) and statement[0].token_type == "VAR":
                                message = "Expect ';' after variable declaration."
                            else:
                                message = "Expect ';' after expression."
                            raise CompileError(f"[line {token.token_line}] Error at ')': {message}")
                        statement.append(token)
                    case "LEFT_BRACE":
                        if parens_depth > 0:
                            raise CompileError("Expect expression.", token.token_line)
                        sub_block_open_counter = 1
                    case "RIGHT_BRACE":
                        raise CompileError(f"Expect expression.", token.token_line)
                    case "ELSE": #leave the else attached to the if
                        if not statement:
                            if not block or not isinstance(block[-1][0], Token) or block[-1][0].token_type not in ("IF", "WHILE", "FOR"):
                                raise CompileError("Expect expression.", token.token_line)
                            statement = block.pop()
                        statement.append(token)
                    case _:
                        statement.append(token)
        if sub_block_open_counter > 0:
            raise CompileError("Expect '}' after block.")
        if len(statement) > 0:
            if isinstance(statement[0], Token) and statement[0].token_type == "FUN":
                check_function(statement)
            block.append(statement)
        return block

    def run_block(block):
        scoped_variables.append({})
        try:
            execute(block)
        finally:
            scoped_variables.pop()

    def is_truthy(value):
        return value is not None and value is not False

    def find_conditions(tokens):
        condition = []
        parens_counter = 0
        for index, token in enumerate(tokens[1:]):
            if token.token_type == "LEFT_PAREN":
                parens_counter += 1
            elif token.token_type == "RIGHT_PAREN":
                parens_counter -= 1
                if parens_counter == 0:
                    condition.append(token)
                    index += 1
                    break
            condition.append(token)
        index += 1 #bypass primary command
        return index, condition

    def run_while(condition, body):
        while not condition or is_truthy(evaluate(condition)):
            run_body(body)

    def run_body(body):
        if not body:
            raise CompileError("Expect expression.")
        if isinstance(body[0], list):
            run_block(body[0])
        else:
            if body[0].token_type == "VAR":
                raise CompileError("Expect expression.")
            execute([body])

    def run_if(tokens):
        body_index, condition = find_conditions(tokens)
        rest = tokens[body_index:]
        body = rest
        else_part = []
        if not (rest and isinstance(rest[0], Token) and rest[0].token_type == "IF"):
            for index, item in enumerate(rest):
                if isinstance(item, Token) and item.token_type == "ELSE":
                    body = rest[:index]
                    else_part = rest[index + 1:]
                    break
        if is_truthy(evaluate(condition)):
            run_body(body)
        elif else_part:
            run_body(else_part)

    def execute(statements):
        for statement in statements:
            if isinstance(statement[0], list):
                run_block(statement[0])
                continue
            match statement[0].token_type:
                case "VAR":
                    variable_value = None
                    if len(statement) > 3:
                        variable_value = evaluate(statement[3:])
                    scoped_variables[-1][statement[1].token_value] = variable_value
                case "PRINT":
                    print(stringify(evaluate(statement[1:])))
                case "FUN":
                    body_index, condition = find_conditions(statement)
                    condition_identifiers = [token for token in condition[1:] if token.token_type == "IDENTIFIER"]
                    scoped_variables[-1][condition[0].token_value] = LoxFunction(condition[0].token_value, condition_identifiers, statement[body_index])
                case "IF":
                    run_if(statement)
                case "WHILE":
                    body_index, condition = find_conditions(statement)
                    run_while(condition, statement[body_index:])
                case "FOR":
                    body_index, header = find_conditions(statement)
                    body = statement[body_index:]
                    parts = [[]]
                    for token in header[1:-1]:
                        if token.token_type == "SEMICOLON":
                            parts.append([])
                        else:
                            parts[-1].append(token)
                    initializer, condition, increment = parts
                    if body and isinstance(body[0], Token) and body[0].token_type == "VAR":
                        raise CompileError("Expect expression.", statement[0].token_line)
                    scoped_variables.append({})
                    try:
                        if initializer:
                            execute([initializer])
                        run_while(condition, [[body, increment] if increment else [body]])
                    finally:
                        scoped_variables.pop()
                case "RETURN":
                    raise ReturnValue(evaluate(statement[1:]) if len(statement) > 1 else None)
                case _:
                    evaluate(statement)

    def evaluate(tokens):
        if len(tokens) == 0:
            raise CompileError("Expect expression.")
        elif len(tokens) == 1:
            match tokens[0].token_type:
                case "IDENTIFIER":
                    for scope in reversed(scoped_variables):
                        if tokens[0].token_value in scope:
                            return scope[tokens[0].token_value]
                    raise RuntimeError(f"Undefined variable '{tokens[0].token_value}'.", tokens[0].token_line)
                case "NUMBER":
                    return float(tokens[0].token_value)
                case "STRING":
                    return tokens[0].token_value.replace('"','')
                case "TRUE":
                    return True
                case "FALSE":
                    return False
                case "NIL":
                    return None
        else:
            last_operator_index = None
            for level in levels:
                parens_counter = 0
                for index, token in enumerate(tokens):
                    if token.token_type == "LEFT_PAREN":
                        parens_counter += 1
                    elif token.token_type == "RIGHT_PAREN":
                        parens_counter -= 1
                    elif token.token_type in level and parens_counter == 0 and index > 0 and tokens[index - 1].token_type not in operator_labels:
                        if token.token_type != "EQUAL" or last_operator_index is None:
                            last_operator_index = index
                if last_operator_index is not None:
                    break
            if last_operator_index is None:
                if tokens[0].token_type == "MINUS":
                    value = evaluate(tokens[1:])
                    if not isinstance(value, float):
                        raise RuntimeError("Operand must be a number.", tokens[0].token_line)
                    return -1 * value
                elif tokens[0].token_type == "BANG":
                    value = evaluate(tokens[1:])
                    return not is_truthy(value)
                elif tokens[0].token_type == "LEFT_PAREN" and tokens[-1].token_type == "RIGHT_PAREN":
                    return evaluate(tokens[1:-1])
                elif tokens[0].token_type == 'IDENTIFIER' and tokens[1].token_type == 'LEFT_PAREN' and tokens[-1].token_type == 'RIGHT_PAREN':
                    fun_data = evaluate(tokens[:1])
                    if isinstance(fun_data, LoxFunction):
                        arguments = []
                        if tokens[2:-1]:
                            arguments = [[]]
                            parens_counter = 0
                            for token in tokens[2:-1]:
                                if token.token_type == "LEFT_PAREN":
                                    parens_counter += 1
                                elif token.token_type == "RIGHT_PAREN":
                                    parens_counter -= 1
                                if token.token_type == "COMMA" and parens_counter == 0:
                                    arguments.append([])
                                else:
                                    arguments[-1].append(token)
                        argument_values = [evaluate(argument) for argument in arguments]
                        if len(fun_data.params) != len(argument_values):
                            raise RuntimeError(f"Expected {len(fun_data.params)} arguments but got {len(argument_values)}.", tokens[0].token_line)
                        if callable(fun_data.body):
                            return fun_data.body(*argument_values)
                        scoped_variables.append({})
                        for index, parameter in enumerate(fun_data.params):
                            scoped_variables[-1][parameter.token_value] = argument_values[index]
                        try:
                            execute(fun_data.body)
                        except ReturnValue as return_value:
                            return return_value.args[0]
                        finally:
                            scoped_variables.pop()
                        return None
                    else:
                        raise RuntimeError(f"Can only call functions and classes.", tokens[0].token_line)
                else:
                    raise RuntimeError(f"can't evaluate: {tokens}", tokens[0].token_line)

            if tokens[last_operator_index].token_type == "EQUAL":
                target = tokens[:last_operator_index]
                if len(target) != 1 or target[0].token_type != "IDENTIFIER":
                    raise CompileError("Invalid assignment target.")
                name = target[0].token_value
                value = evaluate(tokens[last_operator_index + 1:])
                for scope in reversed(scoped_variables):
                    if name in scope:
                        scope[name] = value
                        return value
                raise RuntimeError(f"Undefined variable '{name}'.", tokens[last_operator_index].token_line)

            left = evaluate(tokens[:last_operator_index])
            right = tokens[last_operator_index + 1:]
            match tokens[last_operator_index].token_type:
                case "PLUS":
                    right_value = evaluate(right)
                    if type(left) != type(right_value) or type(left) not in (float, str):
                        raise RuntimeError("Operands must be two numbers or two strings.", tokens[last_operator_index].token_line)
                    return left + right_value
                case "MINUS":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left - right_value
                case "STAR":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left * right_value
                case "SLASH":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left / right_value
                case "GREATER":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left > right_value
                case "LESS":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left < right_value
                case "AND":
                    if not is_truthy(left):
                        return left
                    return evaluate(right)
                case "OR":
                    if is_truthy(left):
                        return left
                    return evaluate(right)
                case "GREATER_EQUAL":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left >= right_value
                case "LESS_EQUAL":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index].token_line)
                    return left <= right_value
                case "EQUAL_EQUAL":
                    right_value = evaluate(right)
                    return type(left) == type(right_value) and left == right_value
                case "BANG_EQUAL":
                    right_value = evaluate(right)
                    return not (type(left) == type(right_value) and left == right_value)

    def print_tokens(tokens):
        for token in tokens:
            if token.token_type == "STRING":
                literal = token.token_value[1:-1]
            elif token.token_type == "NUMBER":
                literal = float(token.token_value)
            else:
                literal = "null"
            print(f"{token.token_type} {token.token_value} {literal}")
        print("EOF  null")

    def stringify(value):
        if value is None:
            return "nil"
        if value is True:
            return "true"
        if value is False:
            return "false"
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, LoxFunction):
            if callable(value.body):
                return "<native fn>"
            return f"<fn {value.name}>"
        return str(value)

    if len(sys.argv) < 3:
        print("Usage: ./your_program.sh tokenize <filename>", file=sys.stderr)
        exit(1)

    command = sys.argv[1]

    try:
        if command == "tokenize":
            filename = sys.argv[2]
            with open(filename) as file:
                file_contents = file.read()
            tokens = scan(file_contents)
            print_tokens(tokens)
            check_scan_errors()
        elif command == "evaluate":
            filename = sys.argv[2]
            with open(filename) as file:
                file_contents = file.read()
            tokens = scan(file_contents)
            check_scan_errors()
            print(stringify(evaluate(tokens)))
        elif command == "parse":
            filename = sys.argv[2]
            with open(filename) as file:
                file_contents = file.read()
            tokens = scan(file_contents)
            check_scan_errors()
            print(parse(tokens))
        elif command == "run":
            filename = sys.argv[2]
            with open(filename) as file:
                file_contents = file.read()
            tokens = scan(file_contents)
            check_scan_errors()
            execute(parse(tokens))
        else:
            raise RuntimeError(f"Unknown command: {command}", 0)
    except RuntimeError as error:
        message, line = error.args
        print(message, file=sys.stderr)
        print(f"[line {line}]", file=sys.stderr)
        sys.exit(70)
    except CompileError as error:
        message = error.args[0]
        print(message, file=sys.stderr)
        sys.exit(65)


if __name__ == "__main__":
    main()
