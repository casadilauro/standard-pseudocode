"""Parse Intermediate Representation Language into Studio's source-mapped statements."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re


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
class Action:
    text: str
    line: int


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


@dataclass(frozen=True)
class ForEach:
    item: str
    line: int
    body: tuple[Statement, ...]


@dataclass(frozen=True)
class Todo:
    text: str
    line: int
    routine: str | None


@dataclass(frozen=True)
class RoutineRef:
    caller: str | None
    line: int
    module: str | None
    name: str
    arity: int | None


@dataclass(frozen=True)
class Routine:
    name: str
    parameters: tuple[Field, ...]
    returns: tuple[Field, ...]
    line: int
    kind: str
    body: tuple[Statement, ...]


@dataclass(frozen=True)
class Switch:
    expression: str
    line: int
    cases: tuple[Or, ...]
    otherwise: Otherwise | None


@dataclass(frozen=True)
class DoWhile:
    line: int
    body: tuple[Statement, ...]
    condition: str
    condition_line: int


Statement = Action | If | While | ForEach | Return | Switch | DoWhile


@dataclass(frozen=True)
class Document:
    body: tuple[Statement, ...]
    records: tuple[Record, ...]
    functions: tuple[Routine, ...]
    imports: tuple[Import, ...]
    todos: tuple[Todo, ...]
    routine_refs: tuple[RoutineRef, ...]


class ParseError(ValueError):
    def __init__(self, line: int, column: int, message: str):
        self.line = line
        self.column = column
        super().__init__(message)


IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_]*"
RELATIVE_PATH = r"(?!/)[^\\:?#\x00-\x1f]+"
SOURCE_LIMIT = 1_048_576
STRING = r'"(?:\\.|[^"\\\n])*"' + "|" + r"'(?:\\.|[^'\\\n])*'"
NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?)(?:[eE][+-]?[0-9]+)?"
TODO = r"!![^\n]*"
COMMENTS = re.compile(
    rf"{STRING}|{TODO}|(?P<line>^[ \t]*//[^\n]*|(?<!\S)//(?=[ \t]+[A-Za-z_])[^\n]*|(?<=  )//[^\n]*)"
    r"|(?P<block>/\*[\s\S]*?(?:\*/|\Z))", re.MULTILINE)
TOKEN = re.compile(rf"{STRING}|{TODO}|{NUMBER}|{IDENTIFIER}|->|==|!=|<=|>=|//|\S")
TYPES = {"string", "int", "float", "number", "bool", "array", "null"}
KEYWORDS = set("""import const struct function procedure return if then else switch case default
                  for in while do and or not is true false input print mock""".split()) | TYPES
PRECEDENCE = {"or": 1, "and": 2, "==": 4, "!=": 4, "<": 4, "<=": 4, ">": 4,
              ">=": 4, "is": 4, "+": 5, "-": 5, "*": 6, "/": 6, "//": 6, "%": 6, "^": 8}


def uncomment(source):
    def mask(match):
        if not match.lastgroup:
            return match[0]
        if match.lastgroup == "block" and not match[0][2:].endswith("*/"):
            line = source.count("\n", 0, match.start()) + 1
            column = match.start() - source.rfind("\n", 0, match.start())
            raise ParseError(line, column, "Close the block comment with */.")
        return re.sub(r"[^\n]", " ", match[0])
    return COMMENTS.sub(mask, source)


class Line:
    def __init__(self, number, text, original, modules):
        self.number = number
        self.modules = modules
        self.routine_refs = []
        self.bindings = set()
        self.routine = None
        self.text = text.rstrip()
        self.tokens = list(TOKEN.finditer(self.text))
        self.todo = None
        if self.tokens[-1][0].startswith("!!"):
            note = self.tokens.pop()
            self.todo = note[0]
            self.text = self.text[:note.start()].rstrip()
        self.pos = 0
        self.indent = len(original) - len(original.lstrip())
        if self.tokens and original[:self.indent].strip(" "):
            raise ParseError(number, 1, "Indent with spaces.")

    def peek(self, offset=0):
        pos = self.pos + offset
        return self.tokens[pos][0] if pos < len(self.tokens) else ""

    def fail(self, message):
        column = self.tokens[self.pos].start() if self.peek() else len(self.text)
        raise ParseError(self.number, column + 1, message)

    def accept(self, token):
        if self.peek() != token:
            return False
        self.pos += 1
        return True

    def require(self, token):
        if not self.accept(token):
            self.fail(f"Expected ‘{token}’.")

    def name(self):
        value = self.peek()
        if not re.fullmatch(IDENTIFIER, value) or value in KEYWORDS:
            self.fail("Expected an identifier.")
        self.pos += 1
        return value

    def span(self, start):
        return self.text[self.tokens[start].start():self.tokens[self.pos - 1].end()]

    def binding(self):
        name = self.name()
        if name in self.modules:
            self.fail(f"‘{name}’ is an imported module name.")
        self.bindings.add(name)
        return name

    def member(self, module):
        self.require(".")
        symbol = self.peek()
        if module not in self.modules:
            self.fail(f"Import ‘{module}’ to use its declarations.")
        if symbol not in self.modules[module]:
            self.fail(f"{module}.irl has no declaration named ‘{symbol}’.")
        self.pos += 1
        return self.modules[module][symbol]

    def annotation(self):
        start = self.pos
        while True:
            if self.accept("array"):
                self.require("[")
                self.annotation()
                self.require("]")
            elif self.peek() in TYPES:
                self.pos += 1
            else:
                name = self.name()
                if self.peek() == "." or name in self.modules:
                    if not isinstance(self.member(name), Record):
                        self.fail("Use a struct name in a type annotation.")
            if not self.accept("|"):
                break
        return self.span(start)

    def expression(self, minimum=1):
        """Consume an expression and report whether it can be assigned to."""
        value = self.peek()
        target = False
        callee = None
        module = None
        if minimum <= 3 and self.accept("not"):
            self.expression(3)
        elif self.accept("+") or self.accept("-"):
            self.expression(7)
        elif self.accept("("):
            self.expression()
            self.require(")")
        elif self.accept("["):
            self.arguments("]")
        elif self.accept("mock"):
            self.require("(")
            self.annotation()
            self.require(")")
        elif re.fullmatch(NUMBER, value) or re.fullmatch(STRING, value) or value in ("true", "false", "null"):
            self.pos += 1
        else:
            name = self.name()
            if name in self.modules:
                symbol = self.member(name)
                if isinstance(symbol, Routine):
                    module, callee = name, symbol.name
            else:
                callee = name
                target = True
        if callee and self.peek() not in ("(", "[", ".", "="):
            self.routine_refs.append(RoutineRef(self.routine, self.number, module, callee, None))
        while self.peek() in ("(", "[", "."):
            if self.accept("("):
                arity = self.arguments(")")
                if callee:
                    self.routine_refs.append(RoutineRef(self.routine, self.number, module, callee, arity))
                target = False
            elif self.accept("["):
                self.expression()
                self.require("]")
            else:
                self.require(".")
                self.name()
            callee = None
        while (rank := PRECEDENCE.get(self.peek(), 0)) >= minimum:
            operator = self.peek()
            self.pos += 1
            self.expression(rank if operator == "^" else rank + 1)
            target = False
        return target

    def arguments(self, close):
        if self.accept(close):
            return 0
        arity = 1
        self.expression()
        while self.accept(","):
            self.expression()
            arity += 1
        self.require(close)
        return arity

    def expr_text(self):
        start = self.pos
        self.expression()
        return self.span(start)

    def end(self):
        if self.peek():
            self.fail(f"Unexpected ‘{self.peek()}’.")


class Parser:
    def __init__(self, source):
        self.raw = source.splitlines()
        self.lines = []
        self.todos = []
        self.modules = {}
        routine = None
        for n, text in enumerate(uncomment("\n".join(self.raw)).split("\n"), 1):
            if not text.strip():
                continue
            line = Line(n, text, self.raw[n - 1], self.modules)
            if line.tokens:
                self.lines.append(line)
                if not line.indent:
                    routine = line.peek(1) if line.peek() in ("function", "procedure") else None
                line.routine = routine
            if line.todo:
                owner = routine if line.indent or line.tokens else None
                self.todos.append(Todo(line.todo, n, owner))
        self.pos = 0

    def child_indent(self, header):
        if self.pos < len(self.lines) and self.lines[self.pos].indent > header.indent:
            return self.lines[self.pos].indent
        end = self.lines[self.pos].number - 1 if self.pos < len(self.lines) else len(self.raw)
        if any(s.strip() and len(s) - len(s.lstrip(" ")) > header.indent
               for s in self.raw[header.number:end]):
            return None  # An indented comment can stand in for an unfinished suite.
        header.fail("Expected an indented body.")

    def rows(self, indent):
        while self.pos < len(self.lines):
            line = self.lines[self.pos]
            if indent is None or line.indent < indent:
                break
            if line.indent > indent:
                line.fail("Unexpected indentation.")
            self.pos += 1
            yield line

    def suite(self, header, *, conditional=False, optional_colon=False):
        if optional_colon:
            header.accept(":")
        elif not (conditional and header.accept("then")):
            header.require(":")
        header.end()
        return tuple(self.statement(line) for line in self.rows(self.child_indent(header)))

    def clause(self, indent, keyword):
        if self.pos < len(self.lines):
            line = self.lines[self.pos]
            if line.indent == indent and line.accept(keyword):
                self.pos += 1
                return line
        return None

    def statement(self, line):
        n = line.number
        if line.accept("if"):
            condition = line.expr_text()
            body = self.suite(line, conditional=True)
            branches, otherwise = [], None
            while clause := self.clause(line.indent, "else"):
                if not clause.accept("if"):
                    otherwise = Otherwise(clause.number, self.suite(clause, optional_colon=True))
                    break
                branches.append(Or(clause.expr_text(), clause.number, self.suite(clause, conditional=True)))
            return If(condition, n, body, otherwise, tuple(branches))
        if line.accept("switch"):
            expression = line.expr_text()
            line.require(":")
            line.end()
            cases, otherwise = [], None
            for clause in self.rows(self.child_indent(line)):
                if not otherwise and clause.accept("case"):
                    cases.append(Or(clause.expr_text(), clause.number, self.suite(clause)))
                elif cases and not otherwise and clause.accept("default"):
                    otherwise = Otherwise(clause.number, self.suite(clause))
                else:
                    clause.fail("Expected a case, optionally followed by a final default.")
            if not cases:
                line.fail("Expected at least one case.")
            return Switch(expression, n, tuple(cases), otherwise)
        if line.accept("for"):
            item = line.binding()
            line.require("in")
            collection = line.expr_text()
            return ForEach(f"{item} in {collection}", n, self.suite(line))
        if line.accept("while"):
            return While(line.expr_text(), n, self.suite(line))
        if line.accept("do"):
            body = self.suite(line)
            test = self.clause(line.indent, "while")
            if test is None:
                line.fail("End the do block with ‘while condition’.")
            condition = test.expr_text()
            test.end()
            return DoWhile(n, body, condition, test.number)
        if line.accept("return"):
            result = line.expr_text() if line.peek() else None
            line.end()
            return Return(n, result)
        # A declaration has a separate variable name just before the assignment.
        assign = next((i for i, t in enumerate(line.tokens) if t[0] == "="), 0)
        declared = (assign >= 2 and line.tokens[assign - 2][0] != "."
                    and re.fullmatch(IDENTIFIER, line.tokens[assign - 1][0]))
        if line.accept("const") or declared:
            line.annotation()
            line.binding()
            line.require("=")
            line.expression()
        else:
            target = line.expression()
            if line.accept("="):
                if not target:
                    line.fail("Expected an assignment target.")
                if line.pos == 2:
                    line.bindings.add(line.tokens[0][0])
                line.expression()
        line.end()
        return Action(line.text.strip(), n)

    def document(self, load):
        imports, records, routines, body = [], [], [], []
        names = set()
        for line in self.rows(0):
            kind = line.peek()
            if kind == "import":
                if body or records or routines:
                    line.fail("Place imports before declarations and statements.")
                line.require("import")
                name = line.name()
                line.end()
                if name in names:
                    line.fail(f"Duplicate import of ‘{name}’.")
                module = Import(name, line.number)
                library = load(module)
                if library.body or any(fn.kind == "procedure" and fn.name == "main" for fn in library.functions):
                    line.fail(f"Imported module {name}.irl must contain library declarations only. Keep main in the entry file.")
                imports.append(module)
                self.modules[name] = {d.name: d for d in (*library.records, *library.functions)}
                names.add(name)
                continue
            if kind not in ("function", "procedure", "struct"):
                body.append(self.statement(line))
                continue
            line.require(kind)
            name = line.name()
            if name in names:
                line.fail(f"Duplicate declaration of ‘{name}’.")
            names.add(name)
            if kind == "struct":
                line.require(":")
                line.end()
                fields = []
                for field in self.rows(self.child_indent(line)):
                    annotation = field.annotation()
                    fields.append(Field(field.name(), annotation, field.number))
                    field.end()
                if not fields:
                    line.fail("Expected at least one typed field.")
                records.append(Record(name, tuple(fields), line.number))
                continue
            line.require("(")
            params = []
            if not line.accept(")"):
                while True:
                    if line.peek(1) in (",", ")"):
                        annotation = ""
                    else:
                        annotation = line.annotation()
                    params.append(Field(line.binding(), annotation, line.number))
                    if not line.accept(","):
                        break
                line.require(")")
            returns = (Field("result", line.annotation(), line.number),) if line.accept("->") else ()
            routines.append(Routine(name, tuple(params), returns, line.number, kind,
                                    self.suite(line, optional_colon=True)))
        local = {fn.name: fn for fn in routines}
        bindings = {}
        for line in self.lines:
            bindings.setdefault(line.routine, set()).update(line.bindings)
        references = []
        for line in self.lines:
            for ref in line.routine_refs:
                if not ref.module and ref.name in bindings[ref.caller]:
                    continue
                fn = self.modules[ref.module][ref.name] if ref.module else local.get(ref.name)
                if fn is None:
                    continue
                expected = len(fn.parameters)
                if ref.arity is not None and expected != ref.arity:
                    unit = "argument" if expected == 1 else "arguments"
                    raise ParseError(ref.line, line.indent + 1,
                                     f"{fn.name} expects {expected} {unit}, got {ref.arity}.")
                references.append(ref)
        return Document(tuple(body), tuple(records), tuple(routines), imports=tuple(imports),
                        todos=tuple(self.todos), routine_refs=tuple(references))


def _parse(source, load) -> Document:
    parser = Parser(source)
    try:
        return parser.document(load)
    except RecursionError:
        line = parser.lines[parser.pos - 1].number if parser.pos else 1
        raise ParseError(line, 1, "IRL nesting is too deep.") from None


def project_path(directory: Path, filename: str) -> Path:
    suffix = Path(filename).suffix
    if suffix != ".irl" or not re.fullmatch(RELATIVE_PATH, filename):
        raise ValueError("Expected a relative .irl path")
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


def parse(source: str, *, base_dir: Path | str = ".", module_name: str | None = None) -> Document:
    cache: dict[str, Document] = {}
    visiting = [module_name] if module_name is not None else []

    def load(module: Import) -> Document:
        name = module.name
        if name in cache:
            return cache[name]
        if name in visiting:
            chain = " → ".join([*visiting, name])
            raise ParseError(module.line, 1, f"Circular import: {chain}.")
        visiting.append(name)
        try:
            path = project_path(Path(base_dir).resolve(), name + ".irl")
            cache[name] = _parse(read_source(path).decode("utf-8"), load)
        except ParseError as error:
            raise ParseError(module.line, 1, f"{name}.irl:{error.line}:{error.column}: {error}") from error
        except (OSError, UnicodeError, OverflowError, RuntimeError) as error:
            raise ParseError(module.line, 1, f"Cannot import {name}.irl: {error}") from error
        finally:
            visiting.pop()
        return cache[name]

    return _parse(source, load)


def parse_file(path: Path | str) -> Document:
    path = Path(path)
    return parse(read_source(path).decode("utf-8"), base_dir=path.parent, module_name=path.stem)
