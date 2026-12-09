EPSILON = "epsilon"  
END_MARKER = "$"     


class GrammarError(Exception):
    pass


class Grammar:
    """
    Attributes:
        nonterminals: set[str] of nonterminal symbols.
        terminals:    set[str] of terminal symbols.
        productions:  list[tuple[str, list[str]]] where the list index is the
                      stable production number. An empty RHS list denotes an
                      epsilon production.
        start_symbol: str, the designated start symbol (a nonterminal).
    """

    def __init__(self, nonterminals, terminals, productions, start_symbol):
        self.nonterminals = set(nonterminals)
        self.terminals = set(terminals)
        # Normalize each production to (lhs, list-of-rhs-symbols).
        self.productions = [(lhs, list(rhs)) for (lhs, rhs) in productions]
        self.start_symbol = start_symbol

    def productions_for(self, nonterminal):
        return [
            (index, rhs)
            for index, (lhs, rhs) in enumerate(self.productions)
            if lhs == nonterminal
        ]

    def production(self, index):
        return self.productions[index]

    def is_epsilon(self, index):
        return len(self.productions[index][1]) == 0

    def get_start_symbol(self):
        return self.start_symbol

    def get_terminals(self):
        return set(self.terminals)

    def get_nonterminals(self):
        return set(self.nonterminals)

    def get_productions(self):
        return [(lhs, list(rhs)) for (lhs, rhs) in self.productions]

    def is_terminal(self, symbol):
        return symbol in self.terminals

    def is_nonterminal(self, symbol):
        return symbol in self.nonterminals

    def validate(self):
        # Terminal / nonterminal name overlap.
        overlap = self.terminals & self.nonterminals
        if overlap:
            name = sorted(overlap)[0]
            raise GrammarError(
                "symbol '%s' is declared both a terminal and a nonterminal" % name
            )

        # Start symbol must be a nonterminal.
        if self.start_symbol not in self.nonterminals:
            raise GrammarError(
                "start symbol '%s' is not among the nonterminals" % self.start_symbol
            )

        # Every RHS symbol must be declared (terminal or nonterminal). EPSILON is
        # represented by an empty RHS list, so it never appears as a symbol here.
        for index, (lhs, rhs) in enumerate(self.productions):
            for symbol in rhs:
                if symbol not in self.terminals and symbol not in self.nonterminals:
                    raise GrammarError(
                        "symbol '%s' used in production %d (for %s) is neither a "
                        "declared terminal nor a nonterminal" % (symbol, index, lhs)
                    )

        # Every nonterminal must have at least one production.
        lhs_with_productions = {lhs for (lhs, _rhs) in self.productions}
        for nonterminal in sorted(self.nonterminals):
            if nonterminal not in lhs_with_productions:
                raise GrammarError(
                    "nonterminal '%s' has no production" % nonterminal
                )


    @staticmethod
    def from_text(text):
        declared_terminals = set()
        start_symbol = None
        productions = []            # list of (lhs, [rhs])
        lhs_symbols = []            # LHS symbols in first-seen order

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue

            if line.startswith("%terminals"):
                parts = line.split()
                declared_terminals.update(parts[1:])
                continue

            if line.startswith("%start"):
                parts = line.split()
                if len(parts) < 2:
                    raise GrammarError("%start directive requires a symbol")
                start_symbol = parts[1]
                continue

            if "->" not in line:
                raise GrammarError("malformed production line: %r" % raw_line)

            lhs_part, rhs_part = line.split("->", 1)
            lhs = lhs_part.strip()
            if not lhs:
                raise GrammarError("production is missing a left-hand side: %r" % raw_line)
            if lhs not in lhs_symbols:
                lhs_symbols.append(lhs)

            for alternative in rhs_part.split("|"):
                symbols = alternative.split()
                if symbols == [EPSILON]:
                    rhs = []            # epsilon: empty RHS
                else:
                    rhs = symbols
                productions.append((lhs, rhs))

        # Nonterminals = every symbol that appears as a LHS.
        nonterminals = set(lhs_symbols)

        if start_symbol is None:
            if not lhs_symbols:
                raise GrammarError("grammar has no productions and no %start directive")
            start_symbol = lhs_symbols[0]

        return Grammar(nonterminals, declared_terminals, productions, start_symbol)
