from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from spe import Import, ParseError, parse, parse_file


class ImportTests(unittest.TestCase):
    def test_sibling_types_in_fields_parameters_and_returns(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "units.spe").write_text("---\ntype: Score\n---")
            types = root / "types.spe"
            types.write_text("import units\n---\ntype: Result\nscore: units.Score\n---")
            source = ("---\nfunction: review\nparameters:\n    items: list[types.Result]\n"
                      "returns:\n    best: types.Result | None\n---\nimport types\n"
                      "---\ntype: Report\nresult: types.Result\n---\nreturn the report")
            path = root / "review.spe"
            path.write_text(source)
            doc = parse_file(path)
            self.assertEqual(doc.imports, (Import("types", 8),))
            self.assertEqual([r.name for r in doc.records], ["Report"])
            self.assertEqual(doc.records[0].fields[0].annotation, "types.Result")
            self.assertEqual(doc.functions[0].parameters[0].annotation, "list[types.Result]")
            self.assertEqual(doc.functions[0].returns[0].annotation, "types.Result | None")
            self.assertEqual(doc.body[0].line, 13)
            for unknown in ("Result", "types.Unknown", "units.Score", "types.Score"):
                with self.subTest(unknown=unknown), self.assertRaises(ParseError) as caught:
                    parse(source.replace("list[types.Result]", unknown), base_dir=root)
                self.assertEqual(caught.exception.line, 4)
            types.write_text("---\ntype: Renamed\n---")
            with self.assertRaisesRegex(ParseError, r"types\.Result"):
                parse_file(path)

    def test_module_errors_point_back_to_the_import(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = "\nimport types\nreturn"
            for contents, message in [(None, "Cannot import types.spe"),
                                      ("---\ntype: Thing\nfield: Missing\n---", "types.spe:3:"),
                                      ("import units\nreturn", "Circular import")]:
                if contents is not None:
                    (root / "types.spe").write_text(contents)
                (root / "units.spe").write_text("import types\nreturn")
                with self.subTest(message=message), self.assertRaisesRegex(ParseError, message) as caught:
                    parse(source, base_dir=root)
                self.assertEqual((caught.exception.line, caught.exception.column), (2, 1))

    def test_import_syntax_and_namespaces(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "units.spe").write_text("---\ntype: Thing\n---")
            (root / "types.spe").write_text("---\ntype: Thing\nother: str\n---")
            src = ("import types\nimport units\n---\ntype: Thing\n"
                   "left: types.Thing\nright: units.Thing\nlocal: Thing\n---")
            self.assertEqual(len(parse(src, base_dir=root).records), 1)
            for source, line in [("import types\nimport types", 2), ("import ../types", 1),
                                 ("return\nimport units", 2), ("if ready,\n    import types", 2)]:
                with self.subTest(source=source), self.assertRaises(ParseError) as caught:
                    parse(source, base_dir=root)
                self.assertEqual(caught.exception.line, line)
