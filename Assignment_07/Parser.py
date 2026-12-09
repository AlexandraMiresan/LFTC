from Grammar import Grammar
from LL1Parser import (
    LL1Parser,
    format_father_sibling_table,
)


TERMINALS = {
    "ID", "CONST", "NEWLINE",
    "KW_LOAD", "KW_INTO", "KW_ALBUM", "KW_ADD", "KW_TO",
    "KW_RESIZE", "KW_CROP", "KW_ROTATE", "KW_GRAYSCALE", "KW_BLUR",
    "KW_OUTPUT", "KW_SAVE", "KW_IF", "KW_ELSE", "KW_END",
    "KW_FOR", "KW_IN", "KW_WIDTH", "KW_HEIGHT",
    "ASSIGN", "PLUS", "MINUS", "MULTIPLY", "DIVIDE",
    "EQUAL", "NOT_EQUAL", "LESS", "GREATER", "LESS_EQUAL", "GREATER_EQUAL",
    "LBRACKET", "RBRACKET", "COMMA", "LPAREN", "RPAREN",
}


_GRAMMAR_TEXT = """
%start program
%terminals ID CONST NEWLINE KW_LOAD KW_INTO KW_ALBUM KW_ADD KW_TO KW_RESIZE KW_CROP KW_ROTATE KW_GRAYSCALE KW_BLUR KW_OUTPUT KW_SAVE KW_IF KW_ELSE KW_END KW_FOR KW_IN KW_WIDTH KW_HEIGHT ASSIGN PLUS MINUS MULTIPLY DIVIDE EQUAL NOT_EQUAL LESS GREATER LESS_EQUAL GREATER_EQUAL LBRACKET RBRACKET COMMA LPAREN RPAREN

# ---- program structure (left-factored) ----
program -> line program_rest
program_rest -> line program_rest | epsilon
line -> statement NEWLINE | NEWLINE

# ---- statement block inside if / for bodies (left-factored) ----
statements -> line statements_rest
statements_rest -> line statements_rest | epsilon

# ---- statement alternatives (each starts with a distinct terminal) ----
statement -> load_statement | album_statement | add_statement | assignment_statement | image_operation | output_statement | save_statement | if_statement | for_statement

# ---- statements ----
load_statement -> KW_LOAD CONST KW_INTO ID
album_statement -> KW_ALBUM ID ASSIGN LBRACKET id_list RBRACKET
id_list -> ID id_list_rest
id_list_rest -> COMMA ID id_list_rest | epsilon
add_statement -> KW_ADD ID KW_TO ID
assignment_statement -> ID ASSIGN expression
output_statement -> KW_OUTPUT ID
save_statement -> KW_SAVE ID CONST

image_operation -> resize_statement | crop_statement | rotate_statement | grayscale_statement | blur_statement
resize_statement -> KW_RESIZE ID expression expression
crop_statement -> KW_CROP ID expression expression
rotate_statement -> KW_ROTATE ID expression
grayscale_statement -> KW_GRAYSCALE ID
blur_statement -> KW_BLUR ID expression

# ---- control flow (left-factored if; for per the BNF) ----
if_statement -> KW_IF condition NEWLINE statements if_tail
if_tail -> KW_END | KW_ELSE NEWLINE statements KW_END
for_statement -> KW_FOR ID KW_IN ID NEWLINE statements KW_END

# ---- condition: a single relational comparison (BNF, not boolean algebra) ----
condition -> expression relational_operator expression
relational_operator -> EQUAL | NOT_EQUAL | LESS | GREATER | LESS_EQUAL | GREATER_EQUAL

# ---- arithmetic (left-recursion eliminated) ----
expression -> term expression_rest
expression_rest -> add_op term expression_rest | epsilon
term -> factor term_rest
term_rest -> mul_op factor term_rest | epsilon
add_op -> PLUS | MINUS
mul_op -> MULTIPLY | DIVIDE
factor -> CONST | ID | image_property | LPAREN expression RPAREN
image_property -> KW_WIDTH LPAREN ID RPAREN | KW_HEIGHT LPAREN ID RPAREN
"""


def build_minidsl_grammar():
    grammar = Grammar.from_text(_GRAMMAR_TEXT)
    grammar.validate()
    return grammar


def pif_to_sequence(pif):
    sequence = [token_code for (token_code, _position) in pif]
    if sequence and sequence[-1] != "NEWLINE":
        sequence.append("NEWLINE")
    return sequence


class DSLParser:

    def __init__(self):
        self.grammar = build_minidsl_grammar()
        self.engine = LL1Parser(self.grammar)   # Req 9.5: must be LL(1)

    def analyze(self, pif):
        sequence = pif_to_sequence(pif)
        result = self.engine.parse(sequence)

        if not result.success:
            return DSLParseResult(
                success=False,
                parse_result=result,
                father_sibling=None,
            )

        return DSLParseResult(
            success=True,
            parse_result=result,
            father_sibling=format_father_sibling_table(
                self.grammar, result.production_sequence
            ),
        )

    def parse(self, pif, symbol_table):
    
        outcome = self.analyze(pif)

        if not outcome.success:
            print("\n=== Syntax Analysis ===")
            print(outcome.parse_result.error_message)
            return False

        print("\n=== Father-Sibling Table ===")
        print(outcome.father_sibling)

        print("\nParsing completed successfully!")
        return True


class DSLParseResult:
    def __init__(self, success, parse_result, father_sibling):
        self.success = success
        self.parse_result = parse_result
        self.father_sibling = father_sibling

    @property
    def production_sequence(self):
        return self.parse_result.production_sequence

    @property
    def error_message(self):
        return self.parse_result.error_message

    @property
    def error_position(self):
        return self.parse_result.error_position

    def __repr__(self):
        return (
            "DSLParseResult(success=%r, production_sequence=%r)"
            % (self.success, self.parse_result.production_sequence)
        )
