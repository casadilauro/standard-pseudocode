from pathlib import Path
import unittest

from irl import parse
from spe import ParseError


class IRLTests(unittest.TestCase):
    def test_todos_are_notes_and_can_be_the_whole_suite(self):
        doc = parse("""!! draft
function unfinished(): !! describe the result
  !! Fetch "new" results /* once // per job
procedure main():
  string label = "!! literal"  // !! ordinary comment
  if true:
    !! fill in this branch
  !! decide on the fallback
  else:
    return label !! replace fallback
  /* !! ordinary block comment */
""")
        unfinished, main = doc.functions
        self.assertEqual(unfinished.body, ())
        self.assertEqual(main.body[0].text, 'string label = "!! literal"')
        self.assertEqual(main.body[1].otherwise.body[0].result, "label")
        self.assertEqual([(n.line, n.routine, n.text) for n in doc.todos], [
            (1, None, "!! draft"), (2, "unfinished", "!! describe the result"),
            (3, "unfinished", '!! Fetch "new" results /* once // per job'),
            (7, "main", "!! fill in this branch"), (8, "main", "!! decide on the fallback"),
            (10, "main", "!! replace fallback"),
        ])

    def test_mock_accepts_one_irl_type_in_an_expression(self):
        doc = parse("""struct Batch:
  int size
procedure main():
  a = mock(int)
  Batch batch = mock(Batch)
  return use(a, mock(array[array[Batch]]))
""")
        assign, typed, result = doc.functions[0].body
        self.assertEqual(assign.text, "a = mock(int)")
        self.assertEqual(typed.text, "Batch batch = mock(Batch)")
        self.assertEqual(result.result, "use(a, mock(array[array[Batch]]))")
        for value in ("mock()", "mock(17)", "mock(string, int)", "mock(a + b)", "mock(array[])"):
            with self.subTest(value=value), self.assertRaises(ParseError):
                parse("return " + value)

    def test_typed_and_untyped_routines_keep_their_own_bodies(self):
        doc = parse("""struct Batch:
  array[array[number]] values
function first(batch, int index) -> array[number]:
  return batch.values[index]
procedure main(items)
  const int index = 0
  return first(items, index)""")
        batch, = doc.records
        self.assertEqual(batch.fields[0].annotation, "array[array[number]]")
        first, main = doc.functions
        self.assertEqual([p.annotation for p in first.parameters], ["", "int"])
        self.assertEqual(first.returns[0].annotation, "array[number]")
        self.assertEqual(first.body[0].result, "batch.values[index]")
        self.assertEqual((main.kind, main.body[0].line, doc.body), ("procedure", 6, ()))

    def test_comments_quotients_and_operators(self):
        doc = parse("""// First line
/* multi-
line */
int n = 5 // 2 // quotient or floor division
float p = total//count + total // (count) * 2 ^ -3 / 4 % 2 - 1
string url = "https://example.test/a/*b*/"  // "unterminated
bool ok = not n == 1 and n != 2 or this is that
n < 10
n <= 10
n > 10
n >= 10
n = n + 1 /* increment */""")
        self.assertEqual(doc.body[0].text, "int n = 5 // 2")
        self.assertIn(" // (count)", doc.body[1].text)
        self.assertIn("https://example.test/a/*b*/", doc.body[2].text)
        self.assertEqual(doc.body[-1].line, 12)
        self.assertEqual(parse("/* setup */ int x = 1").body[0].text, "int x = 1")

    def test_invalid_source_reports_physical_line_and_column(self):
        for text, line in [
            ("if true:\nreturn", 1), ("if true:\n  return\n return", 3),
            ("do:\n  return", 1), ("do:\n  a()\nwhile true:", 3),
            ("switch n:\n  default:\n    return", 2),
            ("switch n:\n  case 1:\n    return\n  default:\n    return\n  case 2:\n    return", 6),
            ("struct X:\n  int", 2), ("int x =", 1), ("return 3 +", 1),
            ("return call(1,,2)", 1), ("/*/", 1), ("x + not y", 1), ("f().a = 1", 1), ("const x = 5", 1), ("/* open", 1),
            ("return float(value)", 1), ('print("hi")', 1), ("return input()", 1),
            ("arbitrary English words", 1), ("if true:\n\treturn", 2),
        ]:
            with self.subTest(text=text), self.assertRaises(ParseError) as error:
                parse(text)
            self.assertEqual(error.exception.line, line)
            self.assertGreaterEqual(error.exception.column, 1)

    def test_if_then_aliases_and_indented_comment_placeholder(self):
        choice, = parse("""if hour < 12 then
  // morning
else if hour < 18 then
  greet()
else
  return""").body
        self.assertEqual(choice.body, ())
        self.assertEqual(choice.or_branches[0].body[0].text, "greet()")
        self.assertEqual(choice.otherwise.body[0].line, 6)

    def test_bundled_example_has_an_entry_point(self):
        example = Path(__file__).resolve().parents[1] / "examples/total.irl"
        self.assertEqual(parse(example.read_text()).functions[-1].name, "main")
