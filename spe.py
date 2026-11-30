"""Parser for Structured Procedural English."""

from __future__ import annotations

from dataclasses import dataclass, replace
import re


@dataclass(frozen=True)
class Given:
    text: str
    line: int
    annotation: str | None = None


@dataclass(frozen=True)
class Field:
    name: str
    annotation: str
    line: int


@dataclass(frozen=True)
class Record:
    name: str
    fields: tuple[Field, ...]
    line: int


@dataclass(frozen=True)
class Action:
    text: str
    line: int


@dataclass(frozen=True)
class Leave:
    line: int
    target_line: int
    name: str | None = None


@dataclass(frozen=True)
class Continue:
    line: int
    target_line: int
    name: str | None = None


@dataclass(frozen=True)
class Return:
    line: int
    result: str | None = None


@dataclass(frozen=True)
class Otherwise:
    line: int
    body: tuple[Statement, ...]


@dataclass(frozen=True)
class Or:
    condition: str
    line: int
    body: tuple[Statement, ...]


@dataclass(frozen=True)
class If:
    condition: str
    line: int
    body: tuple[Statement, ...]
    otherwise: Otherwise | None = None
    or_branches: tuple[Or, ...] = ()


@dataclass(frozen=True)
class While:
    condition: str
    line: int
    body: tuple[Statement, ...]
    name: str | None = None


@dataclass(frozen=True)
class ForEach:
    item: str
    line: int
    body: tuple[Statement, ...]
    name: str | None = None


Statement = Action | If | While | ForEach | Leave | Continue | Return


@dataclass(frozen=True)
class Document:
    given: tuple[Given, ...]
    body: tuple[Statement, ...]
    records: tuple[Record, ...] = ()


class ParseError(ValueError):
    def __init__(self, line: int, column: int, message: str):
        self.line = line
        self.column = column
        super().__init__(message)


KEYWORD = re.compile(
    r"^(given|while|for each|if|or if|or|otherwise|leave|continue|return)(?=\s|[,:]|$)"
)
LOOP_NAME = re.compile(r"[a-z][a-z0-9-]* loop")
NAME = r"[a-z][a-z0-9-]*(?: [a-z][a-z0-9-]*)*"
RECORD_HEADER = re.compile(rf"(?:a|an) ({NAME}) is,")
FIELD = re.compile(rf"(?:(?:a|an) )?({NAME})\s+\(([^()]*)\)(,?)")
PRIMITIVES = {"string", "number", "boolean"}


def read_records(lines: list[str]) -> tuple[list[Record], int]:
    records = []
    names = set()
    i = 0
    while i < len(lines):
        header = lines[i].rstrip()
        if not header:
            i += 1
            continue
        match = RECORD_HEADER.fullmatch(header)
        if not match:
            break
        name = match[1]
        start = i + 1
        if name in names or name in PRIMITIVES or name.startswith("list of "):
            raise ParseError(start, 1, f"Type name ‘{name}’ is already in use or reserved.")
        names.add(name)
        i += 1
        fields = []
        field_names = set()
        comma = True
        while i < len(lines):
            raw = lines[i].rstrip()
            if not raw:
                i += 1
                continue
            if not raw[0].isspace():
                break
            indent = len(raw) - len(raw.lstrip())
            if indent != 4 or not raw.startswith("    "):
                raise ParseError(i + 1, indent + 1, "Indent record fields by four spaces.")
            if not comma:
                previous = fields[-1].line
                raise ParseError(previous, len(lines[previous - 1].rstrip()) + 1, "Separate record fields with a comma.")
            field = FIELD.fullmatch(raw[4:])
            if not field:
                raise ParseError(i + 1, 5, "Write a field name followed by its type in parentheses.")
            field_name, annotation, comma = field.groups()
            if field_name in field_names:
                raise ParseError(i + 1, 5, f"Duplicate field ‘{field_name}’ in ‘{name}’.")
            field_names.add(field_name)
            fields.append(Field(field_name, annotation.strip(), i + 1))
            i += 1
        if not fields:
            raise ParseError(start, len(header), "Declare at least one field in this record.")
        records.append(Record(name, tuple(fields), start))
    return records, i


def parse(source: str) -> Document:
    lines = source.replace("\r\n", "\n").split("\n")
    records, first_statement = read_records(lines)
    types = PRIMITIVES.union(record.name for record in records)
    annotations = types | {"list of " + name + "s" for name in types} | {"list of " + name for name in types}

    def check_type(annotation: str, line: int):
        if annotation not in annotations:
            column = lines[line - 1].rindex("(") + 2
            raise ParseError(line, column, f"Expected a primitive type, declared record, or list type. Got ‘{annotation}’.")

    for record in records:
        for field in record.fields:
            check_type(field.annotation, field.line)
    context = []
    body = []
    parents = []
    loops: dict[int, str | None] = {}

    def close_block():
        nonlocal body
        parent, kind, condition, header_line, delimiter = parents.pop()
        if not body:
            raise ParseError(header_line, delimiter, f"Indent at least one statement under this ‘{kind}’.")
        if kind in ("while", "for each"):
            loop = While if kind == "while" else ForEach
            parent.append(loop(condition, header_line, tuple(body), loops.pop(header_line)))
        elif kind in ("or if", "otherwise"):
            branch = parent[-1]
            if condition:
                alternative = Or(condition, header_line, tuple(body))
                parent[-1] = replace(branch, or_branches=(*branch.or_branches, alternative))
            else:
                parent[-1] = replace(branch, otherwise=Otherwise(header_line, tuple(body)))
        else:
            parent.append(If(condition, header_line, tuple(body)))
        body = parent

    for number in range(first_statement + 1, len(lines) + 1):
        raw = lines[number - 1]
        line = raw.strip()
        if not line:
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        column = indent + 1
        if raw[indent].isspace():
            raise ParseError(number, column, "Use spaces for indentation.")
        if indent % 4:
            raise ParseError(number, column, "Use four spaces per indentation level.")
        if indent > len(parents) * 4:
            raise ParseError(number, column, "Only indent one level after a block header.")
        while indent < len(parents) * 4:
            close_block()
        if RECORD_HEADER.fullmatch(line):
            raise ParseError(number, column, "Place record declarations at the top of the document.")
        keyword = KEYWORD.match(line)
        if keyword and keyword[0] == "or":
            raise ParseError(number, column + 2, "Use ‘or if <condition>,’ for an alternative or ‘otherwise,’ for the fallback.")
        if keyword and keyword[0] in ("if", "or if", "otherwise", "while", "for each"):
            kind = keyword[0]
            if line.endswith(":"):
                raise ParseError(number, indent + len(line), "Replace the final colon with a comma.")
            if not line.endswith(","):
                raise ParseError(number, column + len(line), f"End the ‘{kind}’ header with a comma.")
            condition = line[len(kind):-1].strip()
            if kind == "otherwise" and condition:
                raise ParseError(number, column + len(kind), "Use ‘or if <condition>,’ for a conditional alternative.")
            if kind == "or if" and not condition:
                raise ParseError(number, column + len(kind), "Add a condition after ‘or if’, or use ‘otherwise,’ for the fallback.")
            if kind in ("or if", "otherwise"):
                if not body or not isinstance(body[-1], If) or body[-1].otherwise is not None:
                    raise ParseError(number, column, f"Place ‘{kind}’ after its ‘if’ or previous ‘or if’ at the same indentation.")
            if kind != "otherwise" and (not condition or not line[len(kind)].isspace()):
                expected = "an item" if kind == "for each" else "a condition"
                raise ParseError(number, column + len(kind), f"Add a space and {expected} after ‘{kind}’.")
            if kind in ("while", "for each"):
                predicate, separator, suffix = condition.rpartition(" as ")
                name = suffix if separator and LOOP_NAME.fullmatch(suffix) else None
                if name is not None:
                    if name in loops.values():
                        raise ParseError(number, column, f"An enclosing loop already uses ‘{name}’.")
                    condition = predicate.rstrip()
                loops[number] = name
            parents.append((body, kind, condition, number, indent + len(line)))
            body = []
            continue
        if keyword and keyword[0] in ("leave", "continue"):
            kind = keyword[0]
            name = None
            if line != kind:
                name = line.removeprefix(f"{kind} the ")
                if name == line or not LOOP_NAME.fullmatch(name):
                    raise ParseError(number, column, f"Use ‘{kind}’ or ‘{kind} the <name> loop’.")
            target = next((n for n in reversed(loops) if name is None or loops[n] == name), None)
            if target is None:
                message = f"No enclosing loop named ‘{name}’." if name else f"Use ‘{kind}’ inside a loop."
                raise ParseError(number, column, message)
            statement = Leave if kind == "leave" else Continue
            body.append(statement(number, target, name))
            continue
        if line.endswith(":"):
            raise ParseError(number, indent + len(line), "Remove the trailing colon from this statement.")
        if keyword and keyword[0] == "return":
            suffix = line[keyword.end():]
            if suffix and not suffix[0].isspace():
                raise ParseError(number, column + keyword.end(), "Separate ‘return’ and its result with whitespace.")
            body.append(Return(number, suffix.lstrip() or None))
        elif keyword:
            if parents or body:
                raise ParseError(number, column, "Place initial context before the first statement.")
            if len(line) == 5 or not line[5].isspace():
                raise ParseError(number, 6, "Add a space and some context after ‘given’.")
            text = line[5:].lstrip()
            annotation = None
            suffix = re.search(r"(?:^|\s)\(([^()]*)\)$", text)
            if suffix:
                text = text[:suffix.start()].rstrip()
                if not text:
                    raise ParseError(number, column + line.index("("), "Name the input before its type.")
                annotation = suffix[1].strip()
                check_type(annotation, number)
            context.append(Given(text, number, annotation))
        else:
            body.append(Action(line, number))
    while parents:
        close_block()
    if not body:
        raise ParseError(len(lines), len(lines[-1]) + 1, "Add at least one statement.")
    return Document(tuple(context), tuple(body), tuple(records))
