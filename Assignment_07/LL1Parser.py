
from Grammar import EPSILON, END_MARKER


class ParseResult:
    """
    Attributes:
        success:             True when the input sequence was accepted.
        production_sequence: list[int] of applied production indices, in order.
        error_message:       human-readable diagnostic on failure, else None.
        error_position:      0-based index into the input sequence on failure,
                             else None.
    """

    def __init__(self, success, production_sequence=None,
                 error_message=None, error_position=None):
        self.success = success
        self.production_sequence = (
            list(production_sequence) if production_sequence is not None else []
        )
        self.error_message = error_message
        self.error_position = error_position

    def __repr__(self):
        if self.success:
            return "ParseResult(success=True, production_sequence=%r)" % (
                self.production_sequence,
            )
        return (
            "ParseResult(success=False, error_message=%r, error_position=%r)"
            % (self.error_message, self.error_position)
        )


class Conflict:
    """
    Attributes:
        nonterminal: the LHS nonterminal of the conflicting cell.
        terminal:    the lookahead terminal of the conflicting cell.
        productions: list[int] of the conflicting production indices.
    """

    def __init__(self, nonterminal, terminal, productions):
        self.nonterminal = nonterminal
        self.terminal = terminal
        self.productions = list(productions)

    def __repr__(self):
        return (
            "Conflict(nonterminal=%r, terminal=%r, productions=%r)"
            % (self.nonterminal, self.terminal, self.productions)
        )

    def __eq__(self, other):
        if not isinstance(other, Conflict):
            return NotImplemented
        return (
            self.nonterminal == other.nonterminal
            and self.terminal == other.terminal
            and self.productions == other.productions
        )

    def __hash__(self):
        return hash((self.nonterminal, self.terminal, tuple(self.productions)))


class LL1Parser:
    def __init__(self, grammar):
        self.grammar = grammar
        self.first = {}          
        self.follow = {}         
        self.table = {}          
        self.conflicts = []     
        
        grammar.validate()
        self._compute_first()
        self._compute_follow()
        self._build_table()


    def _compute_first(self):
        # Start every nonterminal with an empty FIRST set.
        self.first = {nt: set() for nt in self.grammar.get_nonterminals()}

        changed = True
        while changed:
            changed = False
            for lhs, rhs in self.grammar.productions:
                # FIRST of this RHS, using the FIRST sets computed so far.
                contribution = self._first_of_sequence_with(rhs, self.first)
                target = self.first[lhs]
                before = len(target)
                target |= contribution
                if len(target) != before:
                    changed = True


    def _compute_follow(self):
        # Start every nonterminal with an empty FOLLOW set.
        self.follow = {nt: set() for nt in self.grammar.get_nonterminals()}
        # The end marker follows the start symbol.
        self.follow[self.grammar.get_start_symbol()].add(END_MARKER)

        changed = True
        while changed:
            changed = False
            for lhs, rhs in self.grammar.productions:
                for position, symbol in enumerate(rhs):
                    if not self.grammar.is_nonterminal(symbol):
                        continue

                    target = self.follow[symbol]
                    before = len(target)

                    # beta = symbols appearing after B in this production.
                    beta = rhs[position + 1:]
                    beta_first = self.first_of_sequence(beta)

                    # FIRST(beta) without epsilon flows into FOLLOW(B) 
                    target |= (beta_first - {EPSILON})

                    # When beta can derive epsilon (or B is last), FOLLOW(A)
                    # flows into FOLLOW(B).
                    if EPSILON in beta_first:
                        target |= self.follow[lhs]

                    if len(target) != before:
                        changed = True

    def _build_table(self):
        self.table = {}
        # Collect colliding production indices per cell so one Conflict record
        # carries all of them, even when three or more productions collide.
        collisions = {}          

        for index, (lhs, rhs) in enumerate(self.grammar.productions):
            rhs_first = self.first_of_sequence(rhs)

            
            lookaheads = set(rhs_first - {EPSILON})

            # When the RHS is nullable, FOLLOW(A) drives the cell too 
            if EPSILON in rhs_first:
                lookaheads |= self.follow[lhs]

            for terminal in lookaheads:
                cell = (lhs, terminal)
                existing = self.table.get(cell)
                if existing is None:
                    self.table[cell] = index
                elif existing != index:
                    # Conflict: record every colliding index for this cell,
                    # keep the first occupant, and keep going 
                    if cell not in collisions:
                        collisions[cell] = [existing]
                    if index not in collisions[cell]:
                        collisions[cell].append(index)

        # Materialize one Conflict per colliding cell 
        self.conflicts = [
            Conflict(nonterminal, terminal, indices)
            for (nonterminal, terminal), indices in collisions.items()
        ]

    def is_ll1(self):

        return self.conflicts == []

    def parse(self, input_sequence):
        # Work on a copy with the end marker appended. The caller's
        # sequence is left untouched.
        remaining = list(input_sequence)
        remaining.append(END_MARKER)

        # Bottom-of-stack end marker, then the start symbol on top.
        stack = [END_MARKER, self.grammar.get_start_symbol()]

        production_sequence = []
        position = 0            # 0-based index of the current input terminal

        while stack:
            top = stack[-1]
            current = remaining[position]

            # Acceptance: end marker meets end marker.
            if top == END_MARKER and current == END_MARKER:
                return ParseResult(
                    success=True, production_sequence=production_sequence
                )

            if self.grammar.is_nonterminal(top):
                # Consult the parsing table for (top, current).
                entry = self.table.get((top, current))
                if entry is None:
                    # No production for this (nonterminal, terminal). The
                    # expected-terminal set is every terminal t' for which
                    # M[top, t'] exists.
                    expected = sorted(
                        terminal
                        for (nonterminal, terminal) in self.table
                        if nonterminal == top
                    )
                    expected_set = "{" + ", ".join(expected) + "}"

                    if current == END_MARKER:
                        # Input exhausted while a nonterminal still needs to be
                        # expanded: premature end of input.
                        return ParseResult(
                            success=False,
                            error_message=(
                                "Syntax error at input position %d: unexpected "
                                "end of input while expanding '%s'; expected one "
                                "of %s." % (position, top, expected_set)
                            ),
                            error_position=position,
                        )

                    # Table miss on a real terminal.
                    return ParseResult(
                        success=False,
                        error_message=(
                            "Syntax error at input position %d: unexpected "
                            "terminal '%s'; expected one of %s."
                            % (position, current, expected_set)
                        ),
                        error_position=position,
                    )

                # Record the applied production, pop the
                # nonterminal, and push its RHS reversed . An epsilon
                # production (empty RHS) pushes nothing.
                production_sequence.append(entry)
                _lhs, rhs = self.grammar.production(entry)
                stack.pop()
                for symbol in reversed(rhs):
                    stack.append(symbol)
                continue

            # The stack top is a terminal (or the end marker that did not match
            # the acceptance branch above).
            if top == current:
                # Terminal match: pop and advance the input.
                stack.pop()
                position += 1
                continue

            if top == END_MARKER:
                # The stack bottom (end marker) is reached but the input is not
                # yet exhausted: trailing input the grammar cannot consume
                return ParseResult(
                    success=False,
                    error_message=(
                        "Syntax error at input position %d: trailing input '%s' "
                        "after a complete parse." % (position, current)
                    ),
                    error_position=position,
                )

            if current == END_MARKER:
                return ParseResult(
                    success=False,
                    error_message=(
                        "Syntax error at input position %d: unexpected end of "
                        "input; still expected terminal '%s'."
                        % (position, top)
                    ),
                    error_position=position,
                )

            # Terminal top differs from the current terminal.
            return ParseResult(
                success=False,
                error_message=(
                    "Syntax error at input position %d: expected terminal '%s' "
                    "but found '%s'." % (position, top, current)
                ),
                error_position=position,
            )

        offending = remaining[position] if position < len(remaining) else END_MARKER
        return ParseResult(
            success=False,
            error_message=(
                "Syntax error at input position %d: parsing stack emptied with "
                "input '%s' remaining." % (position, offending)
            ),
            error_position=position,
        )

    def first_of_sequence(self, symbols):
        return self._first_of_sequence_with(symbols, self.first)

    def _first_of_sequence_with(self, symbols, first_map):
        result = set()
        for symbol in symbols:
            if self.grammar.is_terminal(symbol):
                # A terminal begins the sequence and cannot derive epsilon.
                result.add(symbol)
                return result

            # Nonterminal: add its FIRST without epsilon.
            symbol_first = first_map.get(symbol, set())
            result |= (symbol_first - {EPSILON})

            if EPSILON not in symbol_first:
                # This symbol is not nullable, so nothing past it can begin
                # the sequence and epsilon cannot propagate.
                return result

        # Every symbol was nullable (including the empty-sequence case), so the
        # whole sequence can derive epsilon.
        result.add(EPSILON)
        return result

class TreeNode:
    """
    Attributes:
        index:        1-based creation-order index (Req 11.4).
        symbol:       the grammar symbol (or ``EPSILON`` for an epsilon leaf).
        father:       index of the father node, or ``-1`` for the root.
        left_sibling: index of the immediate left sibling, or ``-1`` when this
                      node is the leftmost child of its father.
    """

    def __init__(self, index, symbol, father, left_sibling):
        self.index = index
        self.symbol = symbol
        self.father = father
        self.left_sibling = left_sibling

    def as_row(self):
        return (self.index, self.symbol, self.father, self.left_sibling)

    def __repr__(self):
        return "TreeNode%r" % (self.as_row(),)


def build_tree_nodes(grammar, production_sequence):
    start = grammar.get_start_symbol()
    if not grammar.is_nonterminal(start):
        raise ValueError("start symbol %r is not a nonterminal" % start)

    root = TreeNode(index=1, symbol=start, father=-1, left_sibling=-1)
    nodes = [root]
    # Frontier of nonterminal nodes awaiting expansion, leftmost first.
    frontier = [root]

    for production_index in production_sequence:
        if not frontier:
            raise ValueError(
                "production %d cannot be applied: no nonterminal left to expand"
                % production_index
            )

        father = frontier.pop(0)
        lhs, rhs = grammar.production(production_index)
        if father.symbol != lhs:
            raise ValueError(
                "production %d expands %r but the leftmost pending nonterminal "
                "is %r" % (production_index, lhs, father.symbol)
            )

        if len(rhs) == 0:
            # Epsilon production: a single epsilon leaf.
            leaf = TreeNode(
                index=len(nodes) + 1,
                symbol=EPSILON,
                father=father.index,
                left_sibling=-1,
            )
            nodes.append(leaf)
            continue

        new_nonterminal_children = []
        previous_child_index = -1       # -1 marks the leftmost child
        for symbol in rhs:
            child = TreeNode(
                index=len(nodes) + 1,
                symbol=symbol,
                father=father.index,
                left_sibling=previous_child_index,
            )
            nodes.append(child)
            previous_child_index = child.index
            if grammar.is_nonterminal(symbol):
                new_nonterminal_children.append(child)

        # The children's nonterminals are expanded before any node already on the
        # frontier, and left-to-right among themselves, to keep the expansion
        # leftmost.
        frontier[0:0] = new_nonterminal_children

    if frontier:
        raise ValueError(
            "production sequence exhausted but %d nonterminal node(s) remain "
            "unexpanded" % len(frontier)
        )

    return nodes


def father_sibling_table(grammar, production_sequence):
    return [node.as_row() for node in build_tree_nodes(grammar, production_sequence)]


def format_father_sibling_table(grammar, production_sequence):
    rows = father_sibling_table(grammar, production_sequence)

    headers = ("index", "symbol", "father", "left-sibling")
    widths = [len(h) for h in headers]
    text_rows = []
    for index, symbol, father, sibling in rows:
        cells = (str(index), str(symbol), str(father), str(sibling))
        text_rows.append(cells)
        for i, cell in enumerate(cells):
            widths[i] = max(widths[i], len(cell))

    def format_row(cells):
        return " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(cells))

    lines = [format_row(headers), "-+-".join("-" * w for w in widths)]
    lines.extend(format_row(cells) for cells in text_rows)
    return "\n".join(lines)



