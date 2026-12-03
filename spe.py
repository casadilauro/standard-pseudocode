"""Parser for Structured Procedural English."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
import re
from typing import TypeVar


@dataclass(frozen=True)
class Given:
    text: str
    line: int


@dataclass(frozen=True)
class Description:
    name: str
    text: str
    line: int


@dataclass(frozen=True)
class Import:
    name: str
    line: int


@dataclass(frozen=True)
class Field:
    name: str
    annotation: str
    line: int


@dataclass(frozen=True)
class TypeRoot:
    line: int


@dataclass(frozen=True)
class Record:
    name: str
    fields: tuple[Field, ...]
    line: int


@dataclass(frozen=True)
class Function:
    name: str
    parameters: tuple[Field, ...]
    returns: tuple[Field, ...]
    line: int


@dataclass(frozen=True)
class Action:
    text: str
    line: int
    target: str | None = None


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
    functions: tuple[Function, ...] = ()
    descriptions: tuple[Description, ...] = ()
    imports: tuple[Import, ...] = ()
    type_root: TypeRoot | None = None


class ParseError(ValueError):
    def __init__(self, line: int, column: int, message: str):
        self.line = line
        self.column = column
        super().__init__(message)


KEYWORD = re.compile(
    r"^(given|while|for each|if|or if|or|otherwise|leave|continue|return)(?=\s|[,:]|$)"
)
LOOP_NAME = re.compile(r"[a-z][a-z0-9-]* loop")
IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_]*"
IMPORT = re.compile(r"import(?:[ \t]+(\S+))?")
DEFINITION = re.compile(rf"(type|function): +({IDENTIFIER})")
ENTRY = re.compile(rf"({IDENTIFIER}):(?: +(.+))?")
DESCRIPTION = re.compile(r"(?:a|an) (\S(?:.*\S)?) is,")
LINK = re.compile(r"\[([^\[\]]*)\]\(([^()]*)\)")
RELATIVE_PATH = r"(?!/)[^\\:?#\x00-\x1f]+"
SPE_PATH = re.compile(RELATIVE_PATH + r"\.spe")
PRIMITIVES = {"string", "number", "integer", "object", "array", "boolean", "null"}
ALIASES = {"str": "string", "Number": "number", "dict": "object", "list": "array",
           "bool": "boolean", "None": "null"}
SOURCE_LIMIT = 1_048_576


@dataclass
class Entry:
    value: str
    line: int
    children: list[tuple[int, str]]


def mapping(rows: list[tuple[int, str]], indent: int) -> dict[str, Entry]:
    entries = {}
    current = None
    for line, raw in rows:
        if raw.startswith(" " * (indent + 1)) and current and not current.value:
            current.children.append((line, raw))
            continue
        match = ENTRY.fullmatch(raw[indent:]) if raw.startswith(" " * indent) else None
        if not match:
            raise ParseError(line, indent + 1, f"Write a mapping entry starting in column {indent + 1}.")
        key, value = match.groups()
        if key in entries:
            raise ParseError(line, indent + 1, f"Duplicate key ‘{key}’.")
        current = entries[key] = Entry(value or "", line, [])
    return entries


def fields(entries: dict[str, Entry]) -> tuple[Field, ...]:
    for key, entry in entries.items():
        if not entry.value:
            raise ParseError(entry.line, 1, f"Add a type annotation for ‘{key}’.")
    return tuple(Field(key, entry.value, entry.line) for key, entry in entries.items())


def arguments_mapping(entry: Entry, indent: int) -> dict[str, Entry]:
    if entry.value == "{}":
        return {}
    if entry.value or not entry.children:
        raise ParseError(entry.line, 1, "Use a field mapping or ‘{}’ for an empty mapping.")
    return mapping(entry.children, indent)


def read_definition(rows: list[tuple[int, str]], opening: int) -> Record | Function | TypeRoot:
    if not rows:
        raise ParseError(opening, 1, "Add an ‘id’, ‘is’ and ‘arguments’ declaration.")
    start, header = rows[0]
    legacy = DEFINITION.fullmatch(header)
    if legacy:
        kind, name = legacy.groups()
        entries = mapping(rows[1:], 0)
        if kind == "type" and "type" in entries:
            raise ParseError(entries["type"].line, 1, "Duplicate key ‘type’.")
        indent = 0
    else:
        envelope = mapping(rows, 0)
        for key in envelope:
            if key not in {"id", "is", "arguments"}:
                raise ParseError(envelope[key].line, 1, f"Unknown declaration key ‘{key}’.")
        for key in ("id", "is", "arguments"):
            if key not in envelope:
                raise ParseError(start, 1, f"Missing ‘{key}’ in this declaration.")
        identifier, parent, arguments = (envelope[k] for k in ("id", "is", "arguments"))
        name, start, kind = identifier.value, identifier.line, parent.value
        if not re.fullmatch(IDENTIFIER, name):
            raise ParseError(start, 1, "Use an identifier for ‘id’.")
        if name == "type" and kind in ("null", "None"):
            if arguments.value not in ("object", "dict"):
                raise ParseError(arguments.line, 1, "The type root takes ‘arguments: object’.")
            return TypeRoot(start)
        if kind not in ("type", "function"):
            raise ParseError(parent.line, 1, "Use ‘is: type’ or ‘is: function’.")
        indent = 4
        entries = arguments_mapping(arguments, indent)

    if kind == "type":
        return Record(name, fields(entries), start)
    sections = {}
    for key, section in entries.items():
        if key not in ("parameters", "returns"):
            raise ParseError(section.line, indent + 1, "Place function fields under ‘parameters:’ or ‘returns:’.")
        if legacy and not section.value and not section.children:
            sections[key] = ()
        else:
            sections[key] = fields(arguments_mapping(section, indent + 4))
    return Function(name, sections.get("parameters", ()), sections.get("returns", ()), start)


def read_definitions(lines: list[str]):
    imports, records, functions = {}, [], []
    names = set()
    type_root = None
    source = ((n, raw.rstrip()) for n, raw in enumerate(lines, 1) if raw.strip())
    first_statement = len(lines)
    for opening, fence in source:
        if match := IMPORT.fullmatch(fence):
            name = match[1]
            if not name or not re.fullmatch(IDENTIFIER, name):
                raise ParseError(opening, 1, "Use ‘import name’ for a sibling name.spe file.")
            if name in imports:
                raise ParseError(opening, 1, f"Duplicate import ‘{name}’.")
            imports[name] = Import(name, opening)
            continue
        if fence != "---":
            first_statement = opening - 1
            break
        rows = []
        for n, raw in source:
            if raw == "---":
                break
            rows.append((n, raw))
        else:
            raise ParseError(opening, 1, "Close this definition with ‘---’ on its own line.")
        definition = read_definition(rows, opening)
        if isinstance(definition, TypeRoot):
            if type_root is not None:
                raise ParseError(definition.line, 1, "Duplicate declaration of the type root.")
            type_root = definition
        else:
            name = definition.name
            if name in names or name in PRIMITIVES or name in ALIASES or name in ("type", "function"):
                raise ParseError(definition.line, 1, f"The name ‘{name}’ is already in use.")
            names.add(name)
            if isinstance(definition, Record):
                records.append(definition)
            else:
                functions.append(definition)
    return list(imports.values()), records, functions, type_root, first_statement


def read_description(lines: list[str], header: int) -> tuple[str, int]:
    start = header
    while start < len(lines) and not lines[start].strip():
        start += 1
    if start == len(lines):
        raise ParseError(header, len(lines[header - 1].rstrip()), "Add a description on the next line.")
    if not lines[start][0].isspace():
        return lines[start].rstrip(), start + 1
    if not lines[start].startswith("    "):
        raise ParseError(start + 1, 1, "Use four spaces to indent a multiline description.")
    end = start + 1
    while end < len(lines) and (lines[end].startswith("    ") or not lines[end].strip()):
        end += 1
    return "\n".join(raw[4:].rstrip() for raw in lines[start:end]).rstrip("\n"), end


def project_path(directory: Path, filename: str, extensions=(".spe",)) -> Path:
    suffix = Path(filename).suffix
    if suffix not in extensions or not re.fullmatch(RELATIVE_PATH, filename):
        raise ValueError(f"Expected a relative {' or '.join(extensions)} path")
    path = (directory / filename).resolve()
    if not path.is_relative_to(directory) or path.suffix != suffix:
        raise PermissionError("Expected a source file inside the source directory.")
    return path


def read_source(path: Path) -> bytes:
    if not path.is_file():
        raise FileNotFoundError(path.name)
    with path.open("rb") as stream:
        data = stream.read(SOURCE_LIMIT + 1)
    if len(data) > SOURCE_LIMIT:
        raise OverflowError("Source exceeds 1 MiB.")
    return data


def parse_file(path: Path | str) -> Document:
    path = Path(path)
    return parse(read_source(path).decode("utf-8"), base_dir=path.parent)


def parse(source: str, *, base_dir: Path | str = ".") -> Document:
    """Resolve each named import from base_dir for this parse only."""
    document, _ = parse_modules(source, base_dir=base_dir)
    return document


def parse_modules(source: str, *, base_dir: Path | str) -> tuple[Document, dict[str, Document]]:
    """Parse a document and the sibling modules reachable through its imports."""
    return resolve_modules(source, base_dir, ".spe", _parse)


Module = TypeVar("Module", bound=Document)


def resolve_modules(source: str, base_dir: Path | str, suffix: str,
                    parser: Callable[[str, Callable[[Import], Module]], Module],
                    module_name: str | None = None) -> tuple[Module, dict[str, Module]]:
    cache: dict[str, Module] = {}
    visiting = [module_name] if module_name is not None else []

    def load(module: Import) -> Module:
        name = module.name
        if name in cache:
            return cache[name]
        if name in visiting:
            chain = " → ".join([*visiting, name])
            raise ParseError(module.line, 1, f"Circular import: {chain}.")
        visiting.append(name)
        try:
            path = project_path(Path(base_dir).resolve(), name + suffix, (suffix,))
            cache[name] = parser(read_source(path).decode("utf-8"), load)
        except ParseError as error:
            raise ParseError(module.line, 1, f"{name}{suffix}:{error.line}:{error.column}: {error}") from error
        except (OSError, UnicodeError, OverflowError, RuntimeError) as error:
            raise ParseError(module.line, 1, f"Cannot import {name}{suffix}: {error}") from error
        finally:
            visiting.pop()
        return cache[name]

    return parser(source, load), cache


def _parse(source: str, load: Callable[[Import], Document]) -> Document:
    lines = source.replace("\r\n", "\n").split("\n")
    imports, records, functions, type_root, first_statement = read_definitions(lines)
    types = PRIMITIVES.union(ALIASES, (record.name for record in records))
    for module in imports:
        types.update(f"{module.name}.{record.name}" for record in load(module).records)
    annotations = types | {f"{array}[{name}]" for array in ("array", "list") for name in types}

    field_groups = [record.fields for record in records]
    field_groups.extend(group for fn in functions for group in (fn.parameters, fn.returns))
    for group in field_groups:
        for field in group:
            if any(member.strip() not in annotations for member in field.annotation.split("|")):
                column = len(lines[field.line - 1].rstrip()) - len(field.annotation) + 1
                raise ParseError(field.line, column,
                                 f"Expected a primitive, local or imported type, or array[Type] in each alternative. Got ‘{field.annotation}’.")
    context = []
    descriptions = []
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

    number = first_statement
    while number < len(lines):
        number += 1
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
        if line == "---":
            raise ParseError(number, column, "Place frontmatter definitions at the top of the document, in column 1.")
        if IMPORT.fullmatch(line):
            raise ParseError(number, column, "Place imports at the top of the document, in column 1.")
        if match := DESCRIPTION.fullmatch(line):
            if parents or body:
                raise ParseError(number, column, "Place descriptions before the first procedure step.")
            text, end = read_description(lines, number)
            descriptions.append(Description(match[1], text, number))
            number = end
            continue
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
            context.append(Given(line[5:].lstrip(), number))
        else:
            link = LINK.fullmatch(line)
            if link:
                label, target = link.groups()
                if not label.strip():
                    raise ParseError(number, column + 1, "Give this subroutine step a description.")
                if not SPE_PATH.fullmatch(target) or target != target.strip():
                    raise ParseError(number, column + link.start(2), "Link to a relative .spe file.")
                body.append(Action(label, number, target))
            else:
                body.append(Action(line, number))
    while parents:
        close_block()
    if not body and not (records or functions or descriptions or imports or type_root):
        raise ParseError(len(lines), len(lines[-1]) + 1, "Add at least one statement.")
    return Document(tuple(context), tuple(body), tuple(records), tuple(functions), tuple(descriptions), tuple(imports), type_root)
