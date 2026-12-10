import sys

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
    levels = [["OR"], ["AND"], ["EQUAL_EQUAL", "BANG_EQUAL"], ["GREATER", "LESS", "GREATER_EQUAL", "LESS_EQUAL"], ["PLUS", "MINUS"], ["STAR", "SLASH"]]
    operator_labels = ["OR", "AND", "GREATER", "LESS", "PLUS", "MINUS", "STAR", "SLASH", "BANG", "EQUAL_EQUAL", "BANG_EQUAL", "GREATER_EQUAL", "LESS_EQUAL"]

    variables = {}
    functions = {}

    def label(word):
        word_type = "IDENTIFIER"
        if word in label_dictionary:
            word_type = label_dictionary[word]
        elif word[0].isdigit():
            word_type = "NUMBER"
        elif word in language_keywords:
            word_type = word.upper()
        elif word[0] == '"':
            word_type = "STRING"

        return (word_type, word)

    def scan(text):
        tokens = []
        line = 1
        i = 0
        while i < len(text):
            character = text[i]

            if character in "!=<>/":
                next_char = text[i + 1] if i + 1 < len(text) else None
                if character in "!=<>" and next_char == "=":
                    tokens.append(label((character + next_char)))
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
                tokens.append(label(character))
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
                    tokens.append(label(text[start:i]))
            elif character.isdigit():
                start = i
                while i < len(text) and (text[i].isdigit() or (text[i] == '.' and '.' not in text[start:i] and i + 1 < len(text) and text[i + 1].isdigit())):
                    i += 1
                tokens.append(label(text[start:i]))
            elif (character == "_" or (character.isascii() and character.isalpha())):
                start = i
                while i < len(text) and ((text[i].isascii() and text[i].isalnum()) or text[i] == "_"):
                    i += 1
                tokens.append(label(text[start:i]))

            else:
                scan_errors.append(f"[line {line}] Error: Unexpected character: {character}")
                i += 1
        return tokens

    def parse(tokens):
        block = []
        statement = []
        sub_block = []
        sub_block_open_counter = 0
        for token_label, token in tokens:
            if sub_block_open_counter > 0:
                if sub_block_open_counter != 1 or token_label != "RIGHT_BRACE":
                    sub_block.append((token_label,token))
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
                        block.append(statement)
                        statement = []
                    case "LEFT_BRACE":
                        sub_block_open_counter = 1
                    case _:
                        statement.append((token_label,token))
        if len(statement) > 0:
            block.append(statement)
        return block

    def execute(statements):
        for statement in statements:
            match statement[0][0]:
                case "VAR":
                    variables[statement[1][1]] = evaluate(statement[3:])
                case "PRINT":
                    print(evaluate(statement[1:]))
                case "FUN":
                    pass
                case "IF":
                    pass

    def evaluate(tokens):
        if len(tokens) == 1:
            match tokens[0][0]:
                case "IDENTIFIER":
                    if tokens[0][1] in variables:
                        return variables[tokens[0][1]]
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
                        last_operator_index = index
                if last_operator_index is not None:
                    break
            if last_operator_index is None:
                if tokens[0][0] == "MINUS":
                    return -1 * evaluate(tokens[1:])
                elif tokens[0][0] == "BANG":
                    return not evaluate(tokens[1:])
                elif tokens[0][0] == "LEFT_PAREN" and tokens[-1][0] == "RIGHT_PAREN":
                    return evaluate(tokens[1:-1])
                else:
                    raise ValueError(f"can't evaluate: {tokens}")


            left = evaluate(tokens[:last_operator_index])
            right = tokens[last_operator_index + 1:]
            match tokens[last_operator_index][0]:
                case "PLUS":
                    return left + evaluate(right)
                case "MINUS":
                    return left - evaluate(right)
                case "STAR":
                    return left * evaluate(right)
                case "SLASH":
                    return left / evaluate(right)
                case "GREATER":
                    return left > evaluate(right)
                case "LESS":
                    return left < evaluate(right)
                case "AND":
                    if not left:
                        return left
                    return evaluate(right)
                case "OR":
                    if left:
                        return left
                    return evaluate(right)
                case "GREATER_EQUAL":
                    return left >= evaluate(right)
                case "LESS_EQUAL":
                    return left <= evaluate(right)
                case "EQUAL_EQUAL":
                    right_value = evaluate(right)
                    return type(left) == type(right_value) and left == right_value
                case "BANG_EQUAL":
                    right_value = evaluate(right)
                    return not (type(left) == type(right_value) and left == right_value)

    def print_tokens(tokens):
        for token_label, text in tokens:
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


    if command == "tokenize":
        filename = sys.argv[2]
        with open(filename) as file:
            file_contents = file.read()
        print_tokens(scan(file_contents))
        for message in scan_errors:
            print(message, file=sys.stderr)
        if scan_errors:
            sys.exit(65)
    elif command == "evaluate":
        filename = sys.argv[2]
        with open(filename) as file:
            file_contents = file.read()
        print(stringify(evaluate(scan(file_contents))))
    elif command == "run":
        filename = sys.argv[2]
        with open(filename) as file:
            file_contents = file.read()
        execute(parse(scan(file_contents)))
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        exit(1)


if __name__ == "__main__":
    main()
