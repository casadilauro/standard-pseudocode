from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from spe import parse_file
from spe_routines import actions, define_routine


class RoutineTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "study.spe"
        self.original = b"if ready,\r\n    collect data\r\notherwise,\r\n    collect data  \r\nreturn\r\n"
        self.root.write_bytes(self.original)

    def test_promote_one_occurrence_then_define_its_child(self):
        child = define_routine(self.root, 4, "read the meter\nreturn the reading\n")
        target = child.relative_to(self.root.parent).as_posix()
        self.assertEqual(self.root.read_bytes(), self.original.replace(
            b"collect data  ", f"[collect data]({target})  ".encode()))
        grandchild = define_routine(child, 1)
        self.assertEqual(grandchild.read_text(), "read the meter\n")
        self.assertEqual([a.target for a in actions(parse_file(self.root).body)], [None, target])
        self.assertEqual(child.parent / parse_file(child).body[0].target, grandchild)

    def test_existing_link_can_be_defined_once(self):
        source = b"[collect data](legacy/measure.spe)"
        self.root.write_bytes(source)
        child = define_routine(self.root, 1, "read meter")
        with self.assertRaises(FileExistsError):
            define_routine(self.root, 1)
        self.assertEqual(self.root.read_bytes(), source)
        self.assertEqual(child.read_text(), "read meter")

    def test_invalid_selection_or_body_leaves_original_intact(self):
        for line, body in [(1, None), (6, None), (4, "while ready,")]:
            with self.assertRaises(ValueError):
                define_routine(self.root, line, body)
        self.assertEqual(list(self.root.parent.iterdir()), [self.root])
        self.assertEqual(self.root.read_bytes(), self.original)

    def test_failed_parent_replace_removes_new_child(self):
        with patch.object(Path, "replace", side_effect=OSError("cannot replace")):
            with self.assertRaises(OSError):
                define_routine(self.root, 4)
        self.assertEqual(list(self.root.parent.rglob("*.spe")), [self.root])
        self.assertEqual(self.root.read_bytes(), self.original)
