"""Parse Intermediate Representation Language into Studio's source-mapped statements."""

from __future__ import annotations

from dataclasses import dataclass
import re

from spe import (Action, Document as SpeDocument, Field, ForEach, Function, IDENTIFIER, If, Or,
                 Otherwise, ParseError, Record, Return, While)


@dataclass(frozen=True)
class Todo:
    text: str
    line: int
    routine: str | None


@dataclass(frozen=True)
class Document(SpeDocument):
    todos: tuple[Todo, ...] = ()


@dataclass(frozen=True)
class Routine(Function):
    kind: str
    body: tuple


@dataclass(frozen=True)
class Switch:
    expression: str
    line: int
    cases: tuple[Or, ...]
    otherwise: Otherwise | None


@dataclass(frozen=True)
class DoWhile:
    line: int
    body: tuple
    condition: str
    condition_line: int


STRING = r'"(?:\\.|[^"\\\n])*"' + "|" + r"'(?:\\.|[^'\\\n])*'"
NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?)(?:[eE][+-]?[0-9]+)?"
TODO = r"!![^\n]*"
COMMENTS = re.compile(
    rf"{STRING}|{TODO}|(?P<line>^[ \t]*//[^\n]*|(?<!\S)//(?=[ \t]+[A-Za-z_])[^\n]*|(?<=  )//[^\n]*)"
    r"|(?P<block>/\*[\s\S]*?(?:\*/|\Z))", re.MULTILINE)
TOKEN = re.compile(rf"{STRING}|{TODO}|{NUMBER}|{IDENTIFIER}|->|==|!=|<=|>=|//|\S")
TYPES = {"string", "int", "float", "number", "bool", "array"}
KEYWORDS = set("""const struct function procedure return if then else switch case default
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
    def __init__(self, number, text, original):
        self.number = number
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

    def annotation(self):
        start = self.pos
        if self.accept("array"):
            self.require("[")
            self.annotation()
            self.require("]")
        elif self.peek() in TYPES:
            self.pos += 1
        else:
            self.name()
        return self.span(start)

    def expression(self, minimum=1):
        """Consume an expression and report whether it can be assigned to."""
        value = self.peek()
        target = False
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
        elif re.fullmatch(NUMBER, value) or re.fullmatch(STRING, value) or value in ("true", "false"):
            self.pos += 1
        else:
            self.name()
            target = True
        while self.peek() in ("(", "[", "."):
            if self.accept("("):
                self.arguments(")")
                target = False
            elif self.accept("["):
                self.expression()
                self.require("]")
            else:
                self.require(".")
                self.name()
        while (rank := PRECEDENCE.get(self.peek(), 0)) >= minimum:
            operator = self.peek()
            self.pos += 1
            self.expression(rank if operator == "^" else rank + 1)
            target = False
        return target

    def arguments(self, close):
        if not self.accept(close):
            self.expression()
            while self.accept(","):
                self.expression()
            self.require(close)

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
        routine = None
        for n, text in enumerate(uncomment("\n".join(self.raw)).split("\n"), 1):
            if not text.strip():
                continue
            line = Line(n, text, self.raw[n - 1])
            if line.tokens:
                self.lines.append(line)
                if not line.indent:
                    routine = line.peek(1) if line.peek() in ("function", "procedure") else None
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
            item = line.name()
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
        named_type = (line.peek() not in KEYWORDS and re.fullmatch(IDENTIFIER, line.peek())
                      and re.fullmatch(IDENTIFIER, line.peek(1)) and line.peek(1) not in KEYWORDS)
        if line.accept("const") or line.peek() in TYPES or named_type:
            line.annotation()
            line.name()
            line.require("=")
            line.expression()
        else:
            target = line.expression()
            if line.accept("="):
                if not target:
                    line.fail("Expected an assignment target.")
                line.expression()
        line.end()
        return Action(line.text.strip(), n)

    def document(self):
        records, routines, body = [], [], []
        names = set()
        for line in self.rows(0):
            kind = line.peek()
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
                    params.append(Field(line.name(), annotation, line.number))
                    if not line.accept(","):
                        break
                line.require(")")
            returns = (Field("result", line.annotation(), line.number),) if line.accept("->") else ()
            routines.append(Routine(name, tuple(params), returns, line.number, kind,
                                    self.suite(line, optional_colon=True)))
        return Document((), tuple(body), tuple(records), tuple(routines), todos=tuple(self.todos))


def parse(source: str) -> Document:
    parser = Parser(source)
    try:
        return parser.document()
    except RecursionError:
        line = parser.lines[max(0, parser.pos - 1)]
        raise ParseError(line.number, line.indent + 1, "IRL nesting is too deep.") from None
