#!/usr/bin/env python3
"""Small SQL dump parser for project-owned world SQL validation.

It intentionally supports the subset of MySQL used by project dump files:
``INSERT [IGNORE] INTO ... (columns) VALUES (...), ...``, absolute ``UPDATE
table SET column = literal ... [WHERE ...]`` and ``DELETE FROM table [WHERE
...]``.  Conditions used by DELETE/UPDATE are parsed and can be evaluated
against an inserted row mapping so validators can prove idempotent cleanup of
owned ranges without executing MySQL.

The parser is not a general SQL engine.  Unsupported syntax raises
``SQLParseError`` rather than silently skipping statements.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

CaseInsensitiveMapping = Mapping[str, Any]


class SQLParseError(ValueError):
    def __init__(self, message: str, *, line: int | None = None, path: str | Path | None = None):
        location = ""
        if path is not None:
            location += str(path)
        if line is not None:
            location += f":{line}"
        if location:
            message = f"{location}: {message}"
        super().__init__(message)


@dataclass(frozen=True)
class InsertStatement:
    table: str
    columns: tuple[str, ...]
    rows: tuple[dict[str, Any], ...]
    ignore: bool
    line: int


@dataclass(frozen=True)
class UpdateStatement:
    table: str
    assignments: dict[str, Any]
    where: str
    line: int


@dataclass(frozen=True)
class DeleteStatement:
    table: str
    where: str
    line: int


@dataclass
class SQLFile:
    path: Path
    text: str
    inserts: list[InsertStatement] = field(default_factory=list)
    updates: list[UpdateStatement] = field(default_factory=list)
    deletes: list[DeleteStatement] = field(default_factory=list)
    other: list[tuple[int, str]] = field(default_factory=list)

    def rows_by_table(self) -> dict[str, list[dict[str, Any]]]:
        result: dict[str, list[dict[str, Any]]] = {}
        for insert in self.inserts:
            result.setdefault(insert.table, []).extend(insert.rows)
        return result


def _split_statements(text: str) -> list[tuple[int, str]]:
    statements: list[tuple[int, str]] = []
    start = 0
    start_line = 1
    line = 1
    i = 0
    n = len(text)

    def consume_quoted(quote: str) -> None:
        nonlocal i, line
        i += 1
        while i < n:
            ch = text[i]
            if ch == "\\" and quote != "`":
                if i + 1 < n and text[i + 1] == "\n":
                    line += 1
                i += 2
                continue
            if ch == quote:
                if i + 1 < n and text[i + 1] == quote:
                    i += 2
                    continue
                i += 1
                return
            if ch == "\n":
                line += 1
            i += 1
        raise SQLParseError("unterminated quoted value", line=start_line)

    while i < n:
        ch = text[i]
        if ch in "'\"`":
            consume_quoted(ch)
            continue
        if ch == "-" and i + 1 < n and text[i + 1] == "-":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                if text[i] == "\n":
                    line += 1
                i += 1
            i = min(i + 2, n)
            continue
        if ch == ";":
            raw = text[start:i].strip()
            if raw:
                statements.append((start_line, raw))
            i += 1
            start = i
            start_line = line
            continue
        if ch == "\n":
            line += 1
        i += 1
    tail = text[start:].strip()
    if tail:
        statements.append((start_line, tail))
    return statements


class _Scanner:
    def __init__(self, text: str, *, path: Path, line: int):
        self.text = text
        self.path = path
        self.base_line = line
        self.pos = 0
        self.n = len(text)

    @property
    def line(self) -> int:
        return self.base_line + self.text.count("\n", 0, self.pos)

    def error(self, message: str) -> SQLParseError:
        return SQLParseError(message, line=self.line, path=self.path)

    def skip_ws(self) -> None:
        while self.pos < self.n:
            ch = self.text[self.pos]
            if ch.isspace():
                self.pos += 1
                continue
            if ch == "-" and self.pos + 1 < self.n and self.text[self.pos + 1] == "-":
                self.pos += 2
                while self.pos < self.n and self.text[self.pos] != "\n":
                    self.pos += 1
                continue
            if ch == "/" and self.pos + 1 < self.n and self.text[self.pos + 1] == "*":
                self.pos += 2
                while (
                    self.pos + 1 < self.n
                    and not (
                        self.text[self.pos] == "*" and self.text[self.pos + 1] == "/"
                    )
                ):
                    self.pos += 1
                if self.pos + 1 >= self.n:
                    raise self.error("unterminated block comment")
                self.pos += 2
                continue
            break

    def at_end(self) -> bool:
        self.skip_ws()
        return self.pos >= self.n

    def peek(self, token: str) -> bool:
        self.skip_ws()
        end = self.pos + len(token)
        if self.text[self.pos:end].upper() != token.upper():
            return False
        if token[-1].isalnum() or token[-1] == "_":
            if end < self.n and (self.text[end].isalnum() or self.text[end] in "_$"):
                return False
        return True

    def expect(self, token: str) -> None:
        if not self.peek(token):
            raise self.error(f"expected {token!r} near {self.text[self.pos:self.pos + 40]!r}")
        self.pos += len(token)

    def expect_char(self, char: str) -> None:
        self.skip_ws()
        if self.pos >= self.n or self.text[self.pos] != char:
            raise self.error(f"expected {char!r} near {self.text[self.pos:self.pos + 40]!r}")
        self.pos += 1

    def identifier(self) -> str:
        self.skip_ws()
        if self.pos >= self.n:
            raise self.error("expected identifier at end of statement")
        ch = self.text[self.pos]
        if ch == "`":
            self.pos += 1
            out: list[str] = []
            while self.pos < self.n:
                ch = self.text[self.pos]
                if ch == "`":
                    if self.pos + 1 < self.n and self.text[self.pos + 1] == "`":
                        out.append("`")
                        self.pos += 2
                        continue
                    self.pos += 1
                    return "".join(out)
                out.append(ch)
                self.pos += 1
            raise self.error("unterminated backtick identifier")
        start = self.pos
        while self.pos < self.n and (
            self.text[self.pos].isalnum() or self.text[self.pos] in "_$"
        ):
            self.pos += 1
        if self.pos == start:
            raise self.error(f"expected identifier near {self.text[self.pos:self.pos + 40]!r}")
        return self.text[start:self.pos]

    def string_literal(self) -> str:
        quote = self.text[self.pos]
        self.pos += 1
        out: list[str] = []
        while self.pos < self.n:
            ch = self.text[self.pos]
            if ch == "\\":
                self.pos += 1
                if self.pos >= self.n:
                    raise self.error("unterminated string escape")
                esc = self.text[self.pos]
                mapping = {
                    "0": "\0",
                    "b": "\b",
                    "n": "\n",
                    "r": "\r",
                    "t": "\t",
                    "Z": "\x1a",
                    "\\": "\\",
                    "'": "'",
                    '"': '"',
                }
                out.append(mapping.get(esc, esc))
                self.pos += 1
                continue
            if ch == quote:
                if self.pos + 1 < self.n and self.text[self.pos + 1] == quote:
                    out.append(quote)
                    self.pos += 2
                    continue
                self.pos += 1
                return "".join(out)
            out.append(ch)
            self.pos += 1
        raise self.error("unterminated string literal")

    def scalar(self) -> Any:
        self.skip_ws()
        if self.pos >= self.n:
            raise self.error("expected value at end of statement")
        ch = self.text[self.pos]
        if ch in "'\"":
            return self.string_literal()
        start = self.pos
        # Collect a bare token: number, NULL, TRUE/FALSE, etc.
        while self.pos < self.n and self.text[self.pos] not in ",) \t\r\n":
            self.pos += 1
        token = self.text[start:self.pos]
        if not token:
            raise self.error("expected value")
        upper = token.upper()
        if upper == "NULL":
            return None
        if upper == "TRUE":
            return 1
        if upper == "FALSE":
            return 0
        if token.lower().startswith("0x"):
            try:
                return int(token, 16)
            except ValueError as exc:
                raise self.error(f"invalid hex literal {token!r}") from exc
        try:
            if any(c in token for c in ".eE"):
                return float(token)
            return int(token)
        except ValueError as exc:
            raise self.error(f"unsupported literal {token!r}") from exc


def _parse_identifier_list(scanner: _Scanner) -> tuple[str, ...]:
    scanner.expect_char("(")
    columns: list[str] = []
    while True:
        columns.append(scanner.identifier())
        scanner.skip_ws()
        if scanner.pos < scanner.n and scanner.text[scanner.pos] == ",":
            scanner.pos += 1
            continue
        scanner.expect_char(")")
        return tuple(columns)


def _parse_values(scanner: _Scanner) -> tuple[dict[str, Any], ...]:
    scanner.expect("VALUES")
    rows: list[dict[str, Any]] = []
    while True:
        scanner.expect_char("(")
        values: list[Any] = []
        while True:
            values.append(scanner.scalar())
            scanner.skip_ws()
            if scanner.pos < scanner.n and scanner.text[scanner.pos] == ",":
                scanner.pos += 1
                continue
            scanner.expect_char(")")
            break
        rows.append(values)
        scanner.skip_ws()
        if scanner.pos < scanner.n and scanner.text[scanner.pos] == ",":
            scanner.pos += 1
            continue
        break
    return rows


def _parse_insert(
    scanner: _Scanner, line: int, ignore: bool
) -> InsertStatement:
    scanner.expect("INTO")
    table = scanner.identifier()
    scanner.skip_ws()
    if scanner.pos >= scanner.n or scanner.text[scanner.pos] != "(":
        raise scanner.error("INSERT requires an explicit column list")
    columns = _parse_identifier_list(scanner)
    raw_rows = _parse_values(scanner)
    if not scanner.at_end():
        raise scanner.error(
            f"unsupported trailing INSERT syntax: {scanner.text[scanner.pos:scanner.pos + 40]!r}"
        )
    rows: list[dict[str, Any]] = []
    for raw_row in raw_rows:
        if len(raw_row) != len(columns):
            raise scanner.error(
                f"INSERT {table}: row has {len(raw_row)} values for {len(columns)} columns"
            )
        rows.append(dict(zip(columns, raw_row)))
    return InsertStatement(table, columns, tuple(rows), ignore, line)


def _parse_update(scanner: _Scanner, line: int) -> UpdateStatement:
    table = scanner.identifier()
    scanner.expect("SET")
    assignments: dict[str, Any] = {}
    while True:
        column = scanner.identifier()
        scanner.skip_ws()
        if scanner.pos >= scanner.n or scanner.text[scanner.pos] != "=":
            raise scanner.error(f"expected '=' after UPDATE column {column!r}")
        scanner.pos += 1
        assignments[column] = scanner.scalar()
        scanner.skip_ws()
        if scanner.pos < scanner.n and scanner.text[scanner.pos] == ",":
            scanner.pos += 1
            continue
        break
    where = ""
    if scanner.peek("WHERE"):
        scanner.expect("WHERE")
        where = scanner.text[scanner.pos:].strip()
        scanner.pos = scanner.n
    if not scanner.at_end():
        raise scanner.error(
            f"unsupported trailing UPDATE syntax: {scanner.text[scanner.pos:scanner.pos + 40]!r}"
        )
    return UpdateStatement(table, assignments, where, line)


def _parse_delete(scanner: _Scanner, line: int) -> DeleteStatement:
    scanner.expect("FROM")
    table = scanner.identifier()
    where = ""
    if scanner.peek("WHERE"):
        scanner.expect("WHERE")
        where = scanner.text[scanner.pos:].strip()
        scanner.pos = scanner.n
    if not scanner.at_end():
        raise scanner.error(
            f"unsupported trailing DELETE syntax: {scanner.text[scanner.pos:scanner.pos + 40]!r}"
        )
    return DeleteStatement(table, where or "1", line)


def parse_sql_text(text: str, path: str | Path = "<sql>") -> SQLFile:
    sql_file = SQLFile(Path(path), text)
    for line, statement in _split_statements(text):
        scanner = _Scanner(statement, path=Path(path), line=line)
        if scanner.peek("INSERT"):
            scanner.expect("INSERT")
            ignore = False
            if scanner.peek("IGNORE"):
                scanner.expect("IGNORE")
                ignore = True
            sql_file.inserts.append(_parse_insert(scanner, line, ignore))
        elif scanner.peek("UPDATE"):
            scanner.expect("UPDATE")
            sql_file.updates.append(_parse_update(scanner, line))
        elif scanner.peek("DELETE"):
            scanner.expect("DELETE")
            sql_file.deletes.append(_parse_delete(scanner, line))
        else:
            sql_file.other.append((line, statement))
    return sql_file


def parse_sql_file(path: str | Path) -> SQLFile:
    path = Path(path)
    return parse_sql_text(path.read_text(encoding="utf-8"), path)


# ---------- condition parser/evaluator ----------

@dataclass(frozen=True)
class _Token:
    kind: str
    value: Any
    pos: int


_CONDITION_TWO_CHAR = {"<=", ">=", "<>", "!=", "||", "&&"}
_CONDITION_KEYWORDS = {"AND", "OR", "NOT", "IN", "BETWEEN", "IS", "NULL", "LIKE", "TRUE", "FALSE"}


def _tokenize_condition(text: str, *, line: int = 0, path: str | Path = "<sql>") -> list[_Token]:
    tokens: list[_Token] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "(),":
            tokens.append(_Token(ch, ch, i))
            i += 1
            continue
        if ch in "<>!=":
            two = text[i : i + 2]
            if two in _CONDITION_TWO_CHAR:
                tokens.append(_Token("OP", two, i))
                i += 2
            else:
                tokens.append(_Token("OP", ch, i))
                i += 1
            continue
        if ch == "=":
            tokens.append(_Token("OP", "=", i))
            i += 1
            continue
        if ch == "`":
            i += 1
            out: list[str] = []
            while i < n:
                if text[i] == "`":
                    if i + 1 < n and text[i + 1] == "`":
                        out.append("`")
                        i += 2
                        continue
                    i += 1
                    break
                out.append(text[i])
                i += 1
            else:
                raise SQLParseError("unterminated backtick identifier in condition", line=line, path=path)
            tokens.append(_Token("IDENT", "".join(out), i))
            continue
        if ch in "'\"":
            quote = ch
            i += 1
            out = []
            while i < n:
                if text[i] == "\\":
                    i += 1
                    if i >= n:
                        raise SQLParseError("unterminated string in condition", line=line, path=path)
                    mapping = {
                        "n": "\n",
                        "r": "\r",
                        "t": "\t",
                        "0": "\0",
                        "\\": "\\",
                        "'": "'",
                        '"': '"',
                    }
                    out.append(mapping.get(text[i], text[i]))
                    i += 1
                    continue
                if text[i] == quote:
                    if i + 1 < n and text[i + 1] == quote:
                        out.append(quote)
                        i += 2
                        continue
                    i += 1
                    break
                out.append(text[i])
                i += 1
            else:
                raise SQLParseError("unterminated string in condition", line=line, path=path)
            tokens.append(_Token("STRING", "".join(out), i))
            continue
        if ch.isdigit() or (ch == "-" and i + 1 < n and (text[i + 1].isdigit() or text[i + 1] == ".")):
            start = i
            i += 1
            while i < n and text[i] in "0123456789.eE+-":
                i += 1
            raw = text[start:i]
            try:
                value: Any = float(raw) if any(c in raw for c in ".eE") else int(raw)
            except ValueError as exc:
                raise SQLParseError(f"invalid number {raw!r} in condition", line=line, path=path) from exc
            tokens.append(_Token("NUMBER", value, i))
            continue
        if ch.isalpha() or ch == "_":
            start = i
            i += 1
            while i < n and (text[i].isalnum() or text[i] in "_$"):
                i += 1
            word = text[start:i]
            upper = word.upper()
            if upper in _CONDITION_KEYWORDS or upper in ("TRUE", "FALSE"):
                tokens.append(_Token(upper, upper, i))
            else:
                tokens.append(_Token("IDENT", word, i))
            continue
        raise SQLParseError(f"unexpected character {ch!r} in condition {text!r}", line=line, path=path)
    return tokens


class _ConditionParser:
    def __init__(self, tokens: Sequence[_Token], *, line: int, path: str | Path):
        self.tokens = list(tokens)
        self.pos = 0
        self.line = line
        self.path = path

    def error(self, message: str) -> SQLParseError:
        return SQLParseError(message, line=self.line, path=self.path)

    def peek(self, index: int = 0) -> _Token | None:
        target = self.pos + index
        return self.tokens[target] if target < len(self.tokens) else None

    def take(self) -> _Token:
        token = self.peek()
        if token is None:
            raise self.error("unexpected end of condition")
        self.pos += 1
        return token

    def expect(self, kind: str) -> _Token:
        token = self.take()
        if token.kind != kind:
            raise self.error(f"expected {kind} in condition, found {token.kind} ({token.value!r})")
        return token

    def parse(self) -> Any:
        node = self.parse_or()
        if self.pos != len(self.tokens):
            token = self.peek()
            raise self.error(f"unexpected token {token.value!r} in condition")
        return node

    def parse_or(self) -> Any:
        node = self.parse_and()
        while self.peek() and self.peek().kind == "OR":
            self.take()
            node = ("or", node, self.parse_and())
        return node

    def parse_and(self) -> Any:
        node = self.parse_factor()
        while self.peek() and self.peek().kind == "AND":
            self.take()
            node = ("and", node, self.parse_factor())
        return node

    def parse_factor(self) -> Any:
        token = self.peek()
        if token is None:
            raise self.error("unexpected end of condition")
        if token.kind == "(":
            self.take()
            node = self.parse_or()
            self.expect(")")
            return node
        if token.kind == "NOT":
            self.take()
            return ("not", self.parse_factor())
        return self.parse_predicate()

    def parse_literal(self) -> Any:
        token = self.take()
        if token.kind in ("NUMBER", "STRING"):
            return token.value
        if token.kind in ("NULL", "TRUE", "FALSE"):
            return {"NULL": None, "TRUE": 1, "FALSE": 0}[token.kind]
        raise self.error(f"expected literal value in condition, found {token.value!r}")

    def parse_predicate(self) -> Any:
        column_token = self.take()
        if column_token.kind != "IDENT":
            raise self.error(f"expected column name in condition, found {column_token.value!r}")
        column = column_token.value
        token = self.peek()
        if token is None:
            raise self.error("incomplete condition predicate")
        negate = False
        if token.kind == "NOT":
            self.take()
            negate = True
            token = self.peek()
            if token is None:
                raise self.error("incomplete condition predicate after NOT")
        if token.kind == "OP":
            self.take()
            value = self.parse_literal()
            node: Any = ("compare", column, token.value, value)
        elif token.kind == "BETWEEN":
            self.take()
            low = self.parse_literal()
            self.expect("AND")
            high = self.parse_literal()
            node = ("between", column, low, high)
        elif token.kind == "IN":
            self.take()
            self.expect("(")
            values = []
            while True:
                values.append(self.parse_literal())
                nxt = self.peek()
                if nxt is None:
                    raise self.error("unterminated IN list")
                if nxt.kind == ",":
                    self.take()
                    continue
                self.expect(")")
                break
            node = ("in", column, tuple(values))
        elif token.kind == "IS":
            self.take()
            if self.peek() and self.peek().kind == "NOT":
                self.take()
                negate = not negate
            self.expect("NULL")
            node = ("is_null", column)
        else:
            raise self.error(f"unsupported predicate near {token.value!r}")
        if negate:
            node = ("not", node)
        return node


def parse_condition(where: str, *, line: int = 0, path: str | Path = "<sql>") -> Any:
    tokens = _tokenize_condition(where, line=line, path=path)
    return _ConditionParser(tokens, line=line, path=path).parse()


def _row_value(row: Mapping[str, Any], column: str) -> Any:
    if column in row:
        return row[column]
    lower = column.lower()
    for key, value in row.items():
        if key.lower() == lower:
            return value
    raise SQLParseError(f"condition references column {column!r} not present in row")


def _eval_ast(node: Any, row: Mapping[str, Any]) -> bool:
    kind = node[0]
    if kind == "or":
        return _eval_ast(node[1], row) or _eval_ast(node[2], row)
    if kind == "and":
        return _eval_ast(node[1], row) and _eval_ast(node[2], row)
    if kind == "not":
        return not _eval_ast(node[1], row)
    if kind == "compare":
        _, column, op, expected = node
        actual = _row_value(row, column)
        if expected is None or actual is None:
            if op == "=":
                return actual is None and expected is None
            if op in ("!=", "<>"):
                return (actual is None) != (expected is None)
            return False
        if isinstance(actual, str) or isinstance(expected, str):
            actual_cmp: Any = str(actual)
            expected_cmp: Any = str(expected)
        else:
            actual_cmp = float(actual)
            expected_cmp = float(expected)
        if op == "=":
            return actual_cmp == expected_cmp
        if op in ("!=", "<>"):
            return actual_cmp != expected_cmp
        if op == "<":
            return actual_cmp < expected_cmp
        if op == "<=":
            return actual_cmp <= expected_cmp
        if op == ">":
            return actual_cmp > expected_cmp
        if op == ">=":
            return actual_cmp >= expected_cmp
        raise SQLParseError(f"unsupported operator {op!r}")
    if kind == "between":
        _, column, low, high = node
        actual = _row_value(row, column)
        if actual is None or low is None or high is None:
            return False
        if isinstance(actual, str) or isinstance(low, str) or isinstance(high, str):
            return str(low) <= str(actual) <= str(high)
        return float(low) <= float(actual) <= float(high)
    if kind == "in":
        _, column, values = node
        actual = _row_value(row, column)
        return any(
            (actual is None and value is None)
            or (
                actual is not None
                and value is not None
                and (
                    str(actual) == str(value)
                    if isinstance(actual, str) or isinstance(value, str)
                    else float(actual) == float(value)
                )
            )
            for value in values
        )
    if kind == "is_null":
        return _row_value(row, node[1]) is None
    raise SQLParseError(f"unsupported condition node {kind!r}")


def condition_matches(
    where: str,
    row: Mapping[str, Any],
    *,
    line: int = 0,
    path: str | Path = "<sql>",
) -> bool:
    """Evaluate a parsed SQL WHERE condition against one row mapping."""

    ast = parse_condition(where, line=line, path=path)
    return _eval_ast(ast, row)
