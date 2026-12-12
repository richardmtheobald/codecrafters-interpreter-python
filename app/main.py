import sys

class CompileError(Exception):
    pass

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
    functions = {}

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

        return (word_type, word, line)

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

    def parse(tokens):
        block = []
        statement = []
        sub_block = []
        sub_block_open_counter = 0
        for token_label, token, line in tokens:
            if sub_block_open_counter > 0:
                if sub_block_open_counter != 1 or token_label != "RIGHT_BRACE":
                    sub_block.append((token_label,token, line))
                if token_label == "LEFT_BRACE":
                    sub_block_open_counter +=1
                elif token_label == "RIGHT_BRACE":
                    sub_block_open_counter -=1
                    if sub_block_open_counter == 0:
                        statement.append(parse(sub_block))
                        block.append(statement)
                        statement = []
                        sub_block = []
            else:
                match token_label:
                    case "SEMICOLON":
                        if not statement:
                            raise CompileError(f"Expect expression.", line)
                        block.append(statement)
                        statement = []
                    case "LEFT_BRACE":
                        sub_block_open_counter = 1
                    case "RIGHT_BRACE":
                        raise CompileError(f"Expect expression.", line)
                    case _:
                        statement.append((token_label,token, line))
        if sub_block_open_counter > 0:
            raise CompileError("Expect '}' after block.")
        if len(statement) > 0:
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

    def run_if(tokens):
        condition = []
        parens_counter = 0
        for index, token_tuple in enumerate(tokens[1:]):
            if token_tuple[0] == "LEFT_PAREN":
                parens_counter += 1
            elif token_tuple[0] == "RIGHT_PAREN":
                parens_counter -= 1
                if parens_counter == 0:
                    condition.append(token_tuple)
                    index += 1
                    break
            condition.append(token_tuple)
        index += 1 #bypass IF
        do_execute = is_truthy(evaluate(condition))
        if isinstance(tokens[index], tuple) and tokens[index][0] == "IF":
            if not do_execute:
                return True
            return run_if(tokens[index:])
        if do_execute:
            if isinstance(tokens[index], list):
                run_block(tokens[index])
            else:
                execute([tokens[index:]])
        return do_execute

    def execute(statements):
        was_last_if_true = False
        for statement in statements:
            if isinstance(statement[0], list):
                run_block(statement[0])
                continue
            match statement[0][0]:
                case "VAR":
                    variable_value = None
                    if len(statement) > 3:
                        variable_value = evaluate(statement[3:])
                    scoped_variables[-1][statement[1][1]] = variable_value
                case "PRINT":
                    print(stringify(evaluate(statement[1:])))
                case "FUN":
                    pass
                case "IF":
                    was_last_if_true = run_if(statement)
                case "ELSE":
                    if not was_last_if_true:
                        if isinstance(statement[1], list):
                            run_block(statement[1])
                        elif statement[1][0] == "IF":
                            was_last_if_true = run_if(statement[1:])
                        else:
                            execute([statement[1:]])
                case _:
                    evaluate(statement)

    def evaluate(tokens):
        if len(tokens) == 0:
            raise CompileError("Expect expression.")
        elif len(tokens) == 1:
            match tokens[0][0]:
                case "IDENTIFIER":
                    for scope in reversed(scoped_variables):
                        if tokens[0][1] in scope:
                            return scope[tokens[0][1]]
                    raise RuntimeError(f"Undefined variable '{tokens[0][1]}'.", tokens[0][2])
                case "NUMBER":
                    return float(tokens[0][1])
                case "STRING":
                    return tokens[0][1].replace('"','')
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
                for index, token_tuple in enumerate(tokens):
                    if token_tuple[0] == "LEFT_PAREN":
                        parens_counter += 1
                    elif token_tuple[0] == "RIGHT_PAREN":
                        parens_counter -= 1
                    elif token_tuple[0] in level and parens_counter == 0 and index > 0 and tokens[index - 1][0] not in operator_labels:
                        if token_tuple[0] != "EQUAL" or last_operator_index is None:
                            last_operator_index = index
                if last_operator_index is not None:
                    break
            if last_operator_index is None:
                if tokens[0][0] == "MINUS":
                    value = evaluate(tokens[1:])
                    if not isinstance(value, float):
                        raise RuntimeError("Operand must be a number.", tokens[0][2])
                    return -1 * value
                elif tokens[0][0] == "BANG":
                    value = evaluate(tokens[1:])
                    return not is_truthy(value)
                elif tokens[0][0] == "LEFT_PAREN" and tokens[-1][0] == "RIGHT_PAREN":
                    return evaluate(tokens[1:-1])
                else:
                    raise RuntimeError(f"can't evaluate: {tokens}", tokens[0][2])

            if tokens[last_operator_index][0] == "EQUAL":
                target = tokens[:last_operator_index]
                if len(target) != 1 or target[0][0] != "IDENTIFIER":
                    raise CompileError("Invalid assignment target.")
                name = target[0][1]
                value = evaluate(tokens[last_operator_index + 1:])
                for scope in reversed(scoped_variables):
                    if name in scope:
                        scope[name] = value
                        return value
                raise RuntimeError(f"Undefined variable '{name}'.", tokens[last_operator_index][2])

            left = evaluate(tokens[:last_operator_index])
            right = tokens[last_operator_index + 1:]
            match tokens[last_operator_index][0]:
                case "PLUS":
                    right_value = evaluate(right)
                    if type(left) != type(right_value) or type(left) not in (float, str):
                        raise RuntimeError("Operands must be two numbers or two strings.", tokens[last_operator_index][2])
                    return left + right_value
                case "MINUS":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left - right_value
                case "STAR":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left * right_value
                case "SLASH":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left / right_value
                case "GREATER":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left > right_value
                case "LESS":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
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
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left >= right_value
                case "LESS_EQUAL":
                    right_value = evaluate(right)
                    if not isinstance(left, float) or not isinstance(right_value, float):
                        raise RuntimeError("Operands must be numbers.", tokens[last_operator_index][2])
                    return left <= right_value
                case "EQUAL_EQUAL":
                    right_value = evaluate(right)
                    return type(left) == type(right_value) and left == right_value
                case "BANG_EQUAL":
                    right_value = evaluate(right)
                    return not (type(left) == type(right_value) and left == right_value)

    def print_tokens(tokens):
        for token_label, text, line in tokens:
            if token_label == "STRING":
                literal = text[1:-1]
            elif token_label == "NUMBER":
                literal = float(text)
            else:
                literal = "null"
            print(f"{token_label} {text} {literal}")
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
