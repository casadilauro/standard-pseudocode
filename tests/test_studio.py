from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

from main import Editor, SOURCE_LIMIT
from spe import parse_file


class StudioTests(unittest.TestCase):
    def test_example_menu_and_diagram_links_reach_the_full_reconstruction(self):
        root = Path(__file__).resolve().parents[1]
        menu = (root / "viewer/index.html").read_text()
        menu_paths = {root / path for path in re.findall(r'href="\?file=(examples/[^"]+\.spe)"', menu)}
        examples = root / "examples"
        overview = examples / "ai-scientist-v2.spe"
        companion_views = {
            examples / "06-produce-final-figures.spe",
            examples / "07-write-manuscript.spe",
            examples / "08-workshop-evaluation.spe",
        }
        self.assertTrue((companion_views | {overview}).issubset(menu_paths))
        pending = [overview]
        visited = set()
        while pending:
            path = pending.pop()
            if path in visited:
                continue
            visited.add(path)
            doc = parse_file(path)
            self.assertTrue(doc.body or doc.records, path)
            for target in re.findall(r"^ *\[[^\]]+\]\(([^)]+)\)$", path.read_text(), re.MULTILINE):
                pending.append(path.parent / target)
            pending.extend(path.with_name(module.name + ".spe") for module in doc.imports)
        procedures = set(examples.glob("[0-9][0-9]-*.spe"))
        self.assertEqual(len(procedures), 27)
        self.assertEqual(visited, (procedures - companion_views) | {overview, examples / "types.spe"})
        for path in menu_paths - visited:
            self.assertTrue(parse_file(path).body, path)
            for target in re.findall(r"^ *\[[^\]]+\]\(([^)]+)\)$", path.read_text(), re.MULTILINE):
                self.assertIn(path.parent / target, visited)

    def test_study_and_linked_subroutines_have_typed_signatures_and_bodies(self):
        root = Path(__file__).resolve().parents[1]
        study = Path("examples/02-run-study.spe")
        targets = re.findall(r"^ *\[[^\]]+\]\(([^)]+)\)$", (root / study).read_text(), re.MULTILINE)
        self.assertEqual(len(targets), 10)
        for target in [study.name, *targets]:
            with self.subTest(target=target), patch.object(Path, "cwd", return_value=root):
                url = "/source?" + urlencode({"file": str(study.parent / target)})
                request = Mock(path=url, wfile=BytesIO())
                Editor.do_GET(request)
                request.send_response.assert_called_once_with(200)
                response = self.post_source(study.parent / target, request.wfile.getvalue())
                response.send_response.assert_called_once_with(200)
                document = json.loads(response.wfile.getvalue())
                self.assertTrue(document["body"])
                fn, = document["functions"]
                self.assertTrue(fn["parameters"])
                self.assertTrue(fn["returns"])

    def post_source(self, filename, data):
        request = Mock(path="/parse?" + urlencode({"file": str(filename)}),
                       headers={"Content-Length": str(len(data))}, rfile=BytesIO(data), wfile=BytesIO())
        Editor.do_POST(request)
        return request

    def test_import_reads_siblings_within_the_project(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "project"
            folder = root / "study"
            folder.mkdir(parents=True)
            (root / "types.spe").write_text("---\ntype: WrongDirectory\n---")
            types = folder / "types.spe"
            types.write_text("---\ntype: Item\n---")
            data = b"import types\n---\ntype: Batch\nitems: list[types.Item]\n---"
            with patch.object(Path, "cwd", return_value=root):
                self.post_source("study/draft.spe", data).send_response.assert_called_once_with(200)
                self.post_source("../draft.spe", data).send_error.assert_called_once_with(403)
                types.unlink()
                outside = root.parent / "outside.spe"
                outside.write_text("---\ntype: Item\n---")
                types.symlink_to(outside)
                response = self.post_source("study/draft.spe", data)
                response.send_response.assert_called_once_with(422)
                self.assertIn("Cannot import types.spe", json.loads(response.wfile.getvalue())["message"])

    def test_read_linked_spe_within_the_project(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / "project"
            (root / "stages").mkdir(parents=True)
            (root / "stages" / "child.typed.spe").write_bytes(b"return\n")
            outside = root.parent / "outside.spe"
            outside.write_bytes(b"private")
            (root / "escape.spe").symlink_to(outside)
            (root / "large.spe").write_bytes(b"x" * (SOURCE_LIMIT + 1))
            for name, status in [
                ("stages/child.typed.spe", 200), ("stages/../missing.spe", 404),
                ("../outside.spe", 403), ("escape.spe", 403), ("notes.txt", 400),
                (str(outside), 400), ("large.spe", 413),
            ]:
                with self.subTest(name=name), patch.object(Path, "cwd", return_value=root):
                    request = Mock(path="/source?" + urlencode({"file": name}), wfile=BytesIO())
                    Editor.do_GET(request)
                    if status == 200:
                        request.send_response.assert_called_once_with(200)
                        self.assertEqual(request.wfile.getvalue(), b"return\n")
                    else:
                        self.assertEqual(request.send_error.call_args.args[0], status)
                        self.assertEqual(request.wfile.getvalue(), b"")
