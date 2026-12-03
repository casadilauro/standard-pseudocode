from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

import irl
import spe


class IRLImportTests(unittest.TestCase):
    def test_imports_link_to_declared_routines_and_types_without_inlining(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "records.irl").write_text("struct Result:\n  int count\n")
            (root / "report.irl").write_text(
                "import records\nfunction make(int count) -> records.Result:\n"
                "  return records.Result(count)\n")
            source = ("import report\nimport records\nprocedure main():\n"
                      "  records.Result | null result = report.make(2)\n"
                      "  return consume(result, report.make)\n")
            doc = irl.parse(source, base_dir=root)
            self.assertEqual([fn.name for fn in doc.functions], ["main"])
            self.assertEqual([i.name for i in doc.imports], ["report", "records"])
            self.assertEqual([(r.module, r.name, r.line, r.arity) for r in doc.routine_refs],
                             [("report", "make", 4, 1), ("report", "make", 5, None)])

    def test_invalid_module_dependencies_and_symbols(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "lib.irl").write_text("function f(x):\n  return x")
            (root / "entry.irl").write_text("procedure main():\n  return")
            (root / "script.irl").write_text("run()")
            (root / "loop.irl").write_text("import loop")
            (root / "bad.irl").write_text("function f():\n  return +")
            for source, message in [
                ("import missing", "Cannot import missing.irl"),
                ("import lib\nimport lib", "Duplicate import"),
                ("import lib\nfunction lib():\n  return", "Duplicate declaration"),
                ("import lib\nfunction helper(lib):\n  return", "imported module name"),
                ("return\nimport lib", "Place imports before"),
                ("import entry", "Keep main in the entry file"),
                ("import script", "library declarations only"),
                ("import loop", "Circular import"),
                ("import bad", "bad.irl:2:"),
                ("import lib\nreturn lib.missing()", "no declaration named"),
                ("import lib\nreturn lib.f()", "expects 1 argument"),
                ("import lib\nreturn mock(lib.f)", "struct name"),
                ("return mock(lib.Result)", "Import ‘lib’"),
            ]:
                with self.subTest(source=source), self.assertRaisesRegex(spe.ParseError, message):
                    irl.parse(source, base_dir=root)

    def test_import_paths_are_relative_sibling_identifiers(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            project.mkdir()
            outside = project.parent / "private.irl"
            outside.write_text("struct Private:\n  int field")
            (project / "escape.irl").symlink_to(outside)
            for module in ("../private", "/private", "escape", '"../private.irl"'):
                with self.subTest(module=module), self.assertRaises(spe.ParseError):
                    irl.parse("import " + module, base_dir=project)

    def test_unsaved_root_cannot_import_its_earlier_saved_version(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "current.irl").write_text("function old():\n  return")
            (root / "helper.irl").write_text("import current")
            with self.assertRaisesRegex(spe.ParseError, "current → helper → current"):
                irl.parse("import helper", base_dir=root, module_name="current")

    def test_callbacks_and_local_bindings(self):
        doc = irl.parse("function f(x):\n  return x\nfunction apply(f):\n  return f(1, 2)\n"
                        "procedure main():\n  return apply(f)")
        self.assertEqual([(r.caller, r.name, r.arity) for r in doc.routine_refs],
                         [("main", "f", None), ("main", "apply", 1)])

    def test_ai_scientist_preserves_the_linked_spe_tree_from_one_main(self):
        folder = Path(__file__).resolve().parents[1] / "examples"
        entry = folder / "ai-scientist-v2.irl"
        documents = {}
        pending = [entry.stem]
        while pending:
            module = pending.pop()
            if module not in documents:
                doc = irl.parse_file(folder / (module + ".irl"))
                documents[module] = doc
                pending.extend(i.name for i in doc.imports)

        edges = {}
        entries = []
        for module, doc in documents.items():
            for fn in doc.functions:
                if fn.kind == "procedure" and fn.name == "main":
                    entries.append((module, fn.name))
                edges[module, fn.name] = {(r.module or module, r.name)
                                          for r in doc.routine_refs if r.caller == fn.name}

        def reachable(start):
            reached = set()
            pending = [start]
            while pending:
                routine = pending.pop()
                if routine not in reached:
                    reached.add(routine)
                    pending.extend(edges[routine])
            return reached

        self.assertEqual(entries, [(entry.stem, "main")])
        self.assertEqual(reachable(entries[0]), set(edges))
        phases = ("ideas", "study", "stages", "nodes", "replication", "figures", "manuscript", "workshop")
        source_ids = {p.name: (phases[int(p.name[:2]) - 1], spe.parse_file(p).functions[0].name)
                      for p in folder.glob("[0-9][0-9]-*.spe")}
        source_ids["ai-scientist-v2.spe"] = entries[0]
        for filename, routine in source_ids.items():
            with self.subTest(source=filename):
                descendants = reachable(routine)
                for target in re.findall(r"^ *\[[^\]]+\]\(([^)]+)\)$", (folder / filename).read_text(), re.M):
                    self.assertIn(source_ids[target], descendants)
        originals = spe.parse_file(folder / "types.spe").records
        translated = {r.name: r for r in documents["types"].records}
        for record in originals:
            self.assertEqual([(f.name, f.annotation) for f in translated[record.name].fields],
                             [(f.name, f.annotation) for f in record.fields])
