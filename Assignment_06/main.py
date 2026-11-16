
from Lexer import Lexer
from Parser import DSLParser


def main():
    with open("input.txt", "r") as file:
        source_code = file.read()

    # Lexical analysis
    lexer = Lexer()
    lexer.tokenize(source_code)

    print("=== LEXICAL ANALYSIS ===")
    lexer.print_results()

    if lexer.errors:
        print("\nParsing cannot continue because lexical errors were found.")
        return

    # Syntactical analysis
    parser = DSLParser()
    parser.parse(lexer.pif, lexer.symbol_table)


if __name__ == "__main__":
    main()
