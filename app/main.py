import sys

def codecrafters_tokenize(text):
    single = {
        "(": "LEFT_PAREN", ")": "RIGHT_PAREN", "{": "LEFT_BRACE", "}": "RIGHT_BRACE",
        ",": "COMMA", ".": "DOT", "-": "MINUS", "+": "PLUS", ";": "SEMICOLON", "*": "STAR",
    }
    double = {
        "!": ("BANG", "BANG_EQUAL"), "=": ("EQUAL", "EQUAL_EQUAL"),
        "<": ("LESS", "LESS_EQUAL"), ">": ("GREATER", "GREATER_EQUAL"),
    }
    keywords = {"and", "class", "else", "false", "for", "fun", "if", "nil", "or",
                "print", "return", "super", "this", "true", "var", "while"}
    had_error = False
    line = 1
    i = 0
    while i < len(text):
        c = text[i]
        if c in single:
            print(f"{single[c]} {c} null")
            i += 1
        elif c in double:
            if i + 1 < len(text) and text[i + 1] == "=":
                print(f"{double[c][1]} {c}= null")
                i += 2
            else:
                print(f"{double[c][0]} {c} null")
                i += 1
        elif c == "/":
            if i + 1 < len(text) and text[i + 1] == "/":
                while i < len(text) and text[i] != "\n":
                    i += 1
            else:
                print("SLASH / null")
                i += 1
        elif c in " \r\t":
            i += 1
        elif c == "\n":
            line += 1
            i += 1
        elif c == '"':
            start = i
            i += 1
            while i < len(text) and text[i] != '"':
                if text[i] == "\n":
                    line += 1
                i += 1
            if i >= len(text):
                print(f"[line {line}] Error: Unterminated string.", file=sys.stderr)
                had_error = True
            else:
                i += 1
                print(f"STRING {text[start:i]} {text[start + 1:i - 1]}")
        elif "0" <= c <= "9":
            start = i
            while i < len(text) and "0" <= text[i] <= "9":
                i += 1
            if i + 1 < len(text) and text[i] == "." and "0" <= text[i + 1] <= "9":
                i += 1
                while i < len(text) and "0" <= text[i] <= "9":
                    i += 1
            lexeme = text[start:i]
            print(f"NUMBER {lexeme} {float(lexeme)}")
        elif (c.isascii() and c.isalpha()) or c == "_":
            start = i
            while i < len(text) and ((text[i].isascii() and text[i].isalnum()) or text[i] == "_"):
                i += 1
            word = text[start:i]
            token_type = word.upper() if word in keywords else "IDENTIFIER"
            print(f"{token_type} {word} null")
        else:
            print(f"[line {line}] Error: Unexpected character: {c}", file=sys.stderr)
            had_error = True
            i += 1
    print("EOF  null")
    if had_error:
        sys.exit(65)

def main():
    if len(sys.argv) < 3:
        print("Usage: ./your_program.sh tokenize <filename>", file=sys.stderr)
        exit(1)

    command = sys.argv[1]
    filename = sys.argv[2]

    if command != "tokenize":
        print(f"Unknown command: {command}", file=sys.stderr)
        exit(1)

    with open(filename) as file:
        file_contents = file.read()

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

    #print(parse(scan(file_contents)))
    #I worked ahead, but now I can't get past the initial tests the tasks wants. This is AI code to get me past those few until the tasks catch up with where I actually am.
    codecrafters_tokenize(file_contents)

if __name__ == "__main__":
    main()
