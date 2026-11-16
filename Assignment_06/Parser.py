
import ply.yacc as yacc
from ply.lex import LexToken


# PIF token codes that PLY will recognise.
tokens = (
    "ID", "INTEGER_CONST", "STRING_CONST", "NEWLINE",

    "KW_ALBUM", "KW_LOAD", "KW_INTO", "KW_ADD", "KW_TO",
    "KW_GRAYSCALE", "KW_BLUR", "KW_RESIZE", "KW_ROTATE",
    "KW_CROP", "KW_OUTPUT", "KW_SAVE",
    "KW_IF", "KW_ELSE", "KW_END",
    "KW_FOR", "KW_IN", "KW_WIDTH", "KW_HEIGHT", "KW_SIZE",
    "KW_TRUE", "KW_FALSE", "KW_AND", "KW_OR", "KW_NOT",

    "ASSIGN", "PLUS", "MINUS", "MULTIPLY", "DIVIDE",
    "EQUAL", "NOT_EQUAL", "LESS", "GREATER",
    "LESS_EQUAL", "GREATER_EQUAL",

    "LBRACKET", "RBRACKET", "COMMA", "LPAREN", "RPAREN"
)


precedence = (
    ("left", "KW_OR"),
    ("left", "KW_AND"),
    ("right", "KW_NOT"),
    ("nonassoc", "EQUAL", "NOT_EQUAL", "LESS", "GREATER",
     "LESS_EQUAL", "GREATER_EQUAL"),
    ("left", "PLUS", "MINUS"),
    ("left", "MULTIPLY", "DIVIDE"),
)


class PIFLexerAdapter:
    """
    Converts the existing PIF into tokens that PLY can read.
    """

    def __init__(self, pif, symbol_table):
        self.pif = pif
        self.symbol_table = symbol_table
        self.position = 0
        self.line = 1

        # Build a dictionary:
        # symbol-table position -> (category, value)
        self.symbols = {}

        for (category, value), position in symbol_table.items():
            self.symbols[position] = (category, value)

    def token(self):
        if self.position >= len(self.pif):
            return None

        token_code, symbol_position = self.pif[self.position]
        self.position += 1

        token = LexToken()
        token.type = token_code
        token.lineno = self.line
        token.lexpos = self.position - 1

        if token_code == "ID":
            token.value = self.symbols[symbol_position][1]

        elif token_code == "CONST":
            value = self.symbols[symbol_position][1]

            # Distinguish strings from integers.
            if value.startswith('"') and value.endswith('"'):
                token.type = "STRING_CONST"
                token.value = value[1:-1]
            else:
                token.type = "INTEGER_CONST"
                token.value = int(value)

        else:
            token.value = token_code

        if token_code == "NEWLINE":
            self.line += 1

        return token


class DSLParser:

    tokens = tokens
    precedence = precedence

    def __init__(self):
        self.productions = []
        self.errors = []

        self.parser = yacc.yacc(
            module=self,
            start="program",
            debug=False,
            write_tables=False
        )

    def record(self, production):
        self.productions.append(production)

    # --------------------------------------------------
    # PROGRAM STRUCTURE
    # --------------------------------------------------

    def p_program(self, p):
        "program : statement_sequence"
        self.record("<program> ::= <statement_sequence>")
        p[0] = True

    def p_statement_sequence_single(self, p):
        "statement_sequence : statement_line"
        self.record("<statement_sequence> ::= <statement_line>")

    def p_statement_sequence_multiple(self, p):
        "statement_sequence : statement_sequence statement_line"
        self.record(
            "<statement_sequence> ::= "
            "<statement_sequence> <statement_line>"
        )

    def p_statement_line_blank(self, p):
        "statement_line : NEWLINE"
        self.record("<statement_line> ::= NEWLINE")

    def p_statement_line(self, p):
        "statement_line : statement NEWLINE"
        self.record("<statement_line> ::= <statement> NEWLINE")

    # --------------------------------------------------
    # STATEMENTS
    # --------------------------------------------------

    def p_statement(self, p):
        """statement : load_statement
                     | album_statement
                     | add_statement
                     | assignment_statement
                     | image_operation
                     | output_statement
                     | save_statement
                     | size_statement
                     | if_statement
                     | for_statement"""
        self.record("<statement> ::= <" + p.slice[1].type + ">")

    def p_load_statement(self, p):
        "load_statement : KW_LOAD STRING_CONST KW_INTO ID"
        self.record(
            "<load_statement> ::= load STRING_CONST into ID"
        )

    def p_album_statement(self, p):
        "album_statement : KW_ALBUM ID ASSIGN LBRACKET identifier_list RBRACKET"
        self.record(
            "<album_statement> ::= album ID = [ <identifier_list> ]"
        )

    def p_identifier_list_single(self, p):
        "identifier_list : ID"
        self.record("<identifier_list> ::= ID")

    def p_identifier_list_multiple(self, p):
        "identifier_list : ID COMMA identifier_list"
        self.record("<identifier_list> ::= ID , <identifier_list>")

    def p_add_statement(self, p):
        "add_statement : KW_ADD ID KW_TO ID"
        self.record("<add_statement> ::= add ID to ID")

    def p_assignment_statement(self, p):
        "assignment_statement : ID ASSIGN expression"
        self.record("<assignment_statement> ::= ID = <expression>")

    # --------------------------------------------------
    # IMAGE OPERATIONS
    # --------------------------------------------------

    def p_image_operation(self, p):
        """image_operation : resize_statement
                           | crop_statement
                           | rotate_statement
                           | grayscale_statement
                           | blur_statement"""
        self.record("<image_operation> ::= <" + p.slice[1].type + ">")

    def p_resize_statement(self, p):
        "resize_statement : KW_RESIZE ID expression expression"
        self.record(
            "<resize_statement> ::= resize ID <expression> <expression>"
        )

    def p_crop_statement(self, p):
        "crop_statement : KW_CROP ID expression expression"
        self.record(
            "<crop_statement> ::= crop ID <expression> <expression>"
        )

    def p_rotate_statement(self, p):
        "rotate_statement : KW_ROTATE ID expression"
        self.record("<rotate_statement> ::= rotate ID <expression>")

    def p_grayscale_statement(self, p):
        "grayscale_statement : KW_GRAYSCALE ID"
        self.record("<grayscale_statement> ::= grayscale ID")

    def p_blur_statement(self, p):
        "blur_statement : KW_BLUR ID expression"
        self.record("<blur_statement> ::= blur ID <expression>")

    def p_size_statement(self, p):
        "size_statement : KW_SIZE ID"
        self.record("<size_statement> ::= size ID")

    # --------------------------------------------------
    # OUTPUT OPERATIONS
    # --------------------------------------------------

    def p_output_statement(self, p):
        "output_statement : KW_OUTPUT ID"
        self.record("<output_statement> ::= output ID")

    def p_save_statement(self, p):
        "save_statement : KW_SAVE ID KW_TO STRING_CONST"
        self.record("<save_statement> ::= save ID to STRING_CONST")

    # --------------------------------------------------
    # CONTROL FLOW
    # --------------------------------------------------

    def p_if_statement(self, p):
        """if_statement : KW_IF boolean_expression NEWLINE statement_sequence KW_END
                        | KW_IF boolean_expression NEWLINE statement_sequence KW_ELSE NEWLINE statement_sequence KW_END"""

        if len(p) == 6:
            self.record(
                "<if_statement> ::= if <boolean_expression> NEWLINE "
                "<statement_sequence> end"
            )
        else:
            self.record(
                "<if_statement> ::= if <boolean_expression> NEWLINE "
                "<statement_sequence> else NEWLINE "
                "<statement_sequence> end"
            )

    def p_for_statement(self, p):
        "for_statement : KW_FOR ID KW_IN ID NEWLINE statement_sequence KW_END"
        self.record(
            "<for_statement> ::= for ID in ID NEWLINE "
            "<statement_sequence> end"
        )

    # --------------------------------------------------
    # BOOLEAN EXPRESSIONS
    # --------------------------------------------------

    def p_boolean_expression(self, p):
        "boolean_expression : boolean_expression KW_OR boolean_term"
        self.record(
            "<boolean_expression> ::= <boolean_expression> or <boolean_term>"
        )

    def p_boolean_expression_term(self, p):
        "boolean_expression : boolean_term"
        self.record("<boolean_expression> ::= <boolean_term>")

    def p_boolean_term(self, p):
        "boolean_term : boolean_term KW_AND boolean_factor"
        self.record(
            "<boolean_term> ::= <boolean_term> and <boolean_factor>"
        )

    def p_boolean_term_factor(self, p):
        "boolean_term : boolean_factor"
        self.record("<boolean_term> ::= <boolean_factor>")

    def p_boolean_factor_not(self, p):
        "boolean_factor : KW_NOT boolean_factor"
        self.record("<boolean_factor> ::= not <boolean_factor>")

    def p_boolean_factor_group(self, p):
        "boolean_factor : LPAREN boolean_expression RPAREN"
        self.record(
            "<boolean_factor> ::= ( <boolean_expression> )"
        )

    def p_boolean_factor_comparison(self, p):
        "boolean_factor : comparison"
        self.record("<boolean_factor> ::= <comparison>")

    def p_boolean_factor_literal(self, p):
        "boolean_factor : boolean_literal"
        self.record("<boolean_factor> ::= <boolean_literal>")

    def p_boolean_literal(self, p):
        """boolean_literal : KW_TRUE
                           | KW_FALSE"""
        self.record("<boolean_literal> ::= " + p[1])

    def p_comparison(self, p):
        "comparison : expression relational_operator expression"
        self.record(
            "<comparison> ::= <expression> <relational_operator> <expression>"
        )

    def p_relational_operator(self, p):
        """relational_operator : EQUAL
                               | NOT_EQUAL
                               | LESS
                               | GREATER
                               | LESS_EQUAL
                               | GREATER_EQUAL"""
        self.record(
            "<relational_operator> ::= " + p[1]
        )

    # --------------------------------------------------
    # ARITHMETIC EXPRESSIONS
    # --------------------------------------------------

    def p_expression_plus(self, p):
        "expression : expression PLUS term"
        self.record("<expression> ::= <expression> + <term>")

    def p_expression_minus(self, p):
        "expression : expression MINUS term"
        self.record("<expression> ::= <expression> - <term>")

    def p_expression_term(self, p):
        "expression : term"
        self.record("<expression> ::= <term>")

    def p_term_multiply(self, p):
        "term : term MULTIPLY factor"
        self.record("<term> ::= <term> * <factor>")

    def p_term_divide(self, p):
        "term : term DIVIDE factor"
        self.record("<term> ::= <term> / <factor>")

    def p_term_factor(self, p):
        "term : factor"
        self.record("<term> ::= <factor>")

    def p_factor_integer(self, p):
        "factor : INTEGER_CONST"
        self.record("<factor> ::= INTEGER_CONST")

    def p_factor_id(self, p):
        "factor : ID"
        self.record("<factor> ::= ID")

    def p_factor_image_property(self, p):
        "factor : image_property"
        self.record("<factor> ::= <image_property>")

    def p_factor_group(self, p):
        "factor : LPAREN expression RPAREN"
        self.record("<factor> ::= ( <expression> )")

    def p_image_property(self, p):
        """image_property : KW_WIDTH LPAREN ID RPAREN
                          | KW_HEIGHT LPAREN ID RPAREN"""
        self.record(
            "<image_property> ::= " + p[1] + " ( ID )"
        )

    # --------------------------------------------------
    # ERROR HANDLING
    # --------------------------------------------------

    def p_error(self, p):
        if p:
            message = (
                f"Syntax error at line {p.lineno}: "
                f"unexpected token '{p.value}' ({p.type})"
            )
        else:
            message = "Syntax error: unexpected end of input"

        self.errors.append(message)

    # --------------------------------------------------
    # PARSE PIF
    # --------------------------------------------------

    def parse(self, pif, symbol_table):
        self.productions = []
        self.errors = []

        # PLY expects a NEWLINE after the last statement.
        # Add one if the source did not already end with a newline.
        pif = list(pif)

        if pif and pif[-1][0] != "NEWLINE":
            pif.append(("NEWLINE", -1))

        adapter = PIFLexerAdapter(pif, symbol_table)

        result = self.parser.parse(lexer=adapter)

        if self.errors:
            print("\nSyntax errors:")
            for error in self.errors:
                print(error)
            return False

        if result is None:
            print("\nParsing failed.")
            return False

        print("\n=== Production Sequence ===")
        for number, production in enumerate(self.productions, start=1):
            print(f"{number}. {production}")

        print("\nParsing completed successfully!")
        return True
