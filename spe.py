"""Parser for Structured Procedural English."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
import re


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
FIELD = re.compile(rf"({IDENTIFIER}): +(.+)")
DESCRIPTION = re.compile(r"(?:a|an) (\S(?:.*\S)?) is,")
LINK = re.compile(r"\[([^\[\]]*)\]\(([^()]*)\)")
SPE_PATH = re.compile(r"(?!/)[^\\:?#\x00-\x1f]+\.spe")
PRIMITIVES = {"str", "Number", "bool", "string", "number", "boolean", "None"}
SOURCE_LIMIT = 1_048_576


def read_definitions(lines: list[str]) -> tuple[list[Import], list[Record], list[Function], int]:
    imports, records, functions = {}, [], []
    names = {"type": set(PRIMITIVES) | {"list"}, "function": set()}
    source = ((n, raw.rstrip()) for n, raw in enumerate(lines, 1) if raw.strip())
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
            return list(imports.values()), records, functions, opening - 1
        start, header = next(source, (opening, ""))
        match = DEFINITION.fullmatch(header)
        if not match:
            raise ParseError(start, 1, "Start the definition with ‘type: Name’ or ‘function: name’.")
        kind, name = match.groups()
        if name in names[kind]:
            raise ParseError(start, 1, f"The {kind} name ‘{name}’ is already in use.")
        names[kind].add(name)

        fields: dict[str, Field] = {}
        sections: dict[str, dict[str, Field]] = {}
        for n, raw in source:
            if raw == "---":
                break
            if kind == "function" and raw in ("parameters:", "returns:"):
                section = raw[:-1]
                if section in sections:
                    raise ParseError(n, 1, f"Duplicate ‘{section}’ section.")
                fields = sections[section] = {}
                continue
            indent = 0 if kind == "type" else 4
            if kind == "function" and not sections:
                raise ParseError(n, 1, "Place function fields under ‘parameters:’ or ‘returns:’.")
            field = FIELD.fullmatch(raw[indent:]) if raw.startswith(" " * indent) else None
            if not field:
                raise ParseError(n, indent + 1, f"Write ‘name: Type’ starting in column {indent + 1}.")
            key, annotation = field.groups()
            if key in fields or (kind == "type" and key == "type"):
                raise ParseError(n, indent + 1, f"Duplicate field ‘{key}’ in ‘{name}’.")
            fields[key] = Field(key, annotation, n)
        else:
            raise ParseError(opening, 1, "Close this definition with ‘---’ on its own line.")
        if kind == "type":
            records.append(Record(name, tuple(fields.values()), start))
        else:
            parameters = tuple(sections.get("parameters", {}).values())
            returns = tuple(sections.get("returns", {}).values())
            functions.append(Function(name, parameters, returns, start))
    return list(imports.values()), records, functions, len(lines)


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


def project_path(directory: Path, filename: str) -> Path:
    if not SPE_PATH.fullmatch(filename):
        raise ValueError("Expected a relative .spe path")
    path = (directory / filename).resolve()
    if not path.is_relative_to(directory) or path.suffix != ".spe":
        raise PermissionError("Expected a .spe file inside the source directory.")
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
    cache: dict[str, tuple[str, ...]] = {}
    visiting: list[str] = []

    def exports(module: Import) -> tuple[str, ...]:
        name = module.name
        if name in cache:
            return cache[name]
        if name in visiting:
            chain = " → ".join([*visiting, name])
            raise ParseError(module.line, 1, f"Circular import: {chain}.")
        visiting.append(name)
        try:
            path = project_path(Path(base_dir).resolve(), name + ".spe")
            imported = _parse(read_source(path).decode("utf-8"), exports)
        except ParseError as error:
            raise ParseError(module.line, 1, f"{name}.spe:{error.line}:{error.column}: {error}") from error
        except (OSError, UnicodeError, OverflowError, RuntimeError) as error:
            raise ParseError(module.line, 1, f"Cannot import {name}.spe: {error}") from error
        finally:
            visiting.pop()
        cache[name] = tuple(f"{name}.{record.name}" for record in imported.records)
        return cache[name]

    return _parse(source, exports)


def _parse(source: str, exports: Callable[[Import], tuple[str, ...]]) -> Document:
    lines = source.replace("\r\n", "\n").split("\n")
    imports, records, functions, first_statement = read_definitions(lines)
    types = PRIMITIVES.union(record.name for record in records)
    for module in imports:
        types.update(exports(module))
    annotations = types | {f"list[{name}]" for name in types}

    field_groups = [record.fields for record in records]
    field_groups.extend(group for fn in functions for group in (fn.parameters, fn.returns))
    for group in field_groups:
        for field in group:
            if any(member.strip() not in annotations for member in field.annotation.split("|")):
                column = len(lines[field.line - 1].rstrip()) - len(field.annotation) + 1
                raise ParseError(field.line, column,
                                 f"Expected a primitive, local or imported type, or list[Type] in each alternative. Got ‘{field.annotation}’.")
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
    if not body and not (records or functions or descriptions or imports):
        raise ParseError(len(lines), len(lines[-1]) + 1, "Add at least one statement.")
    return Document(tuple(context), tuple(body), tuple(records), tuple(functions), tuple(descriptions), tuple(imports))
