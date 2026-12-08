import sys

def main():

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
        "!":"BANG"
    }
    language_keywords = ["and", "class", "else", "false", "for", "fun", "if", "nil", "or", "print", "return", "super", "this", "true", "var", "while"]
    levels = [["OR"], ["AND"], ["GREATER", "LESS"], ["PLUS", "MINUS"], ["STAR", "SLASH"]]
    operator_labels = ["OR", "AND", "GREATER", "LESS", "PLUS", "MINUS", "STAR", "SLASH", "BANG"]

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
        word = ""
        in_double_quotes = False
        in_single_quotes = False
        in_comment = False
        for index, character in enumerate(text):
            if in_comment:
                if character == "\n":
                    in_comment = False
            else:
                match character:
                    case '/':
                        if not in_single_quotes and not in_double_quotes:
                            next_char = text[index + 1] if index + 1 < len(text) else None
                            if next_char == "/":
                                in_comment = True
                            else:
                                word += character
                        else:
                            word += character
                    case '"':
                        if not in_single_quotes:
                            if in_double_quotes:
                                in_double_quotes = False
                            else:
                                in_double_quotes = True
                        word += character
                    case "'":
                        if not in_double_quotes:
                            if in_single_quotes:
                                in_single_quotes = False
                            else:
                                in_single_quotes = True
                        word += character
                    case ";" | "(" | ")" | "{" | "}" | ",":
                        if not in_single_quotes and not in_double_quotes:
                            if len(word) > 0:
                                tokens.append(label(word))
                                word = ""
                            tokens.append(label(character))
                        else:
                            word += character
                    case " " | "\n" | "\t":
                        if not in_single_quotes and not in_double_quotes:
                            if len(word) > 0:
                                tokens.append(label(word))
                                word = ""
                        else:
                            word += character
                    case _:
                        word += character
        if len(word) > 0:
            tokens.append(label(word))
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

    if len(sys.argv) < 3:
        print("Usage: ./your_program.sh tokenize <filename>", file=sys.stderr)
        exit(1)

    command = sys.argv[1]


    if command == "tokenize":
        filename = sys.argv[2]
        with open(filename) as file:
            file_contents = file.read()
        execute(parse(scan(file_contents)))
    elif command == "evaluate":
        filename = sys.argv[2]
        with open(filename) as file:
            file_contents = file.read()
        results = evaluate(scan(file_contents))
        match results:
            case True:
                print("true")
            case False:
                print("false")
            case None:
                print("nil")
            case _:
                print(results)
    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        exit(1)


if __name__ == "__main__":
    main()
