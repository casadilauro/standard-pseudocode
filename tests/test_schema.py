from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from spe_schema import json_schema


class SchemaTests(unittest.TestCase):
    def test_research_topic_and_base_types(self):
        types = """---
id: type
is: null
arguments: object
---
---
id: ResearchTopic
is: type
arguments:
    body: string
---
"""
        primitives = ["string", "number", "integer", "object", "array", "boolean", "null"]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "types.spe"
            path.write_text(types + "---\nid: Values\nis: type\narguments:\n"
                            + "".join(f"    {t}: {t}\n" for t in primitives) + "---")
            self.assertEqual(json_schema(path, "ResearchTopic"), {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "title": "ResearchTopic", "type": "object",
                "properties": {"body": {"type": "string"}}, "required": ["body"],
            })
            self.assertEqual(json_schema(path, "Values")["properties"],
                             {t: {"type": t} for t in primitives})
            with self.assertRaisesRegex(ValueError, "No record"):
                json_schema(path, "type")

    def test_recursive_imports_are_bundled_in_their_declaring_scope(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "study.spe"
            path.write_text("import types\n---\nid: Topic\nis: type\narguments:\n"
                            "    next: array[types.Topic] | null\n---")
            (path.parent / "types.spe").write_text(
                "import units\n---\nid: Topic\nis: type\narguments:\n"
                "    related: list[Topic]\n    score: units.Score\n---")
            (path.parent / "units.spe").write_text("---\ntype: Score\nvalue: Number\n---")
            schema = json_schema(path, "Topic")
            ref = {"$ref": "#/$defs/types.Topic"}
            self.assertEqual(schema["properties"]["next"], {
                "anyOf": [{"type": "array", "items": ref}, {"type": "null"}]})
            self.assertEqual(schema["required"], ["next"])
            self.assertEqual(schema["$defs"]["types.Topic"]["properties"], {
                "related": {"type": "array", "items": ref}, "score": {"$ref": "#/$defs/units.Score"}})
            self.assertEqual(schema["$defs"]["units.Score"]["properties"], {"value": {"type": "number"}})
            imported = json_schema(path, "types.Topic")
            self.assertEqual(imported["properties"]["related"]["items"], {"$ref": "#"})
            self.assertEqual(set(imported["$defs"]), {"units.Score"})
            with self.assertRaisesRegex(ValueError, "No record"):
                json_schema(path, "units.Score")
