
import os

from Lexer import Lexer
from Parser import DSLParser

from Grammar import Grammar, GrammarError
from LL1Parser import LL1Parser, format_father_sibling_table


HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "input.txt")
SEMINAR_GRAMMAR = os.path.join(HERE, "tests", "seminar7_grammar.txt")
SEMINAR_SEQUENCE = os.path.join(HERE, "tests", "seminar7_sequence.txt")


def read_sequence_file(path):
    tokens = []
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            tokens.extend(line.split())
    return tokens


def _format_set(symbols):
    return "{ " + ", ".join(sorted(symbols)) + " }"


def run_engine(grammar, sequence):
    engine = LL1Parser(grammar)

    print("=== FIRST sets ===")
    for nonterminal in sorted(engine.first):
        print("FIRST(%s) = %s" % (nonterminal, _format_set(engine.first[nonterminal])))

    print("\n=== FOLLOW sets ===")
    for nonterminal in sorted(engine.follow):
        print("FOLLOW(%s) = %s" % (nonterminal, _format_set(engine.follow[nonterminal])))

    print("\n=== Parsing table ===")
    if engine.is_ll1():
        print("Grammar is LL(1): no conflicts (%d non-empty cells)." % len(engine.table))
    else:
        print("Grammar is NOT LL(1); conflicts:")
        for conflict in engine.conflicts:
            print("  %r" % (conflict,))
        return

    print("\n=== Input sequence ===")
    print(" ".join(sequence) if sequence else "(empty)")

    result = engine.parse(sequence)
    if not result.success:
        print("\n=== Result ===")
        print("Parsing FAILED at input position %s:" % result.error_position)
        print(result.error_message)
        return

    print("\n=== Father-Sibling Table ===")
    print(format_father_sibling_table(grammar, result.production_sequence))

    print("\nParsing completed successfully!")


def run_seminar():
    print("# REQUIREMENT 1 - Seminar #")

    with open(SEMINAR_GRAMMAR) as handle:
        grammar_text = handle.read()

    try:
        grammar = Grammar.from_text(grammar_text)
        grammar.validate()
    except GrammarError as error:
        print("Grammar error: %s" % error)
        return

    sequence = read_sequence_file(SEMINAR_SEQUENCE)
    run_engine(grammar, sequence)


def run_minidsl():
    print("# REQUIREMENT 2 - miniDSL #")

    with open(SOURCE, "r") as file:
        source_code = file.read()

    # Lexical analysis
    lexer = Lexer()
    lexer.tokenize(source_code)

    print("=== LEXICAL ANALYSIS ===")
    lexer.print_results()

    if lexer.errors:
        print("\nParsing cannot continue because lexical errors were found.")
        return

    # Syntactical analysis (LL(1))
    parser = DSLParser()
    parser.parse(lexer.pif, lexer.symbol_table)


def main():
    run_seminar()
    run_minidsl()


if __name__ == "__main__":
    main()
