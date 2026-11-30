from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

from main import Editor, SOURCE_LIMIT


class StudioTests(unittest.TestCase):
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
