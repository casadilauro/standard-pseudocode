import unittest
from pathlib import Path

from spe import Action, Continue, Document, Field, ForEach, Given, If, Leave, Or, Otherwise, ParseError, Record, Return, While, parse


class ParserTests(unittest.TestCase):
    def test_records_and_ordered_inputs(self):
        source = (
            "a report is,\n    a title (string),\n    a confidence score (number),\n"
            "    results (list of findings)\n\n"
            "a finding is,\n    an observation (string),\n    accepted (boolean),\n"
            "    tags (list of strings),\n\n"
            "given a draft (report)\ngiven a baseline\ngiven previous results (list of findings)\n"
            "return the draft"
        )
        doc = parse(source.replace("\n", "\r\n"))
        self.assertEqual(doc.records, (
            Record("report", (Field("title", "string", 2), Field("confidence score", "number", 3),
                              Field("results", "list of findings", 4)), 1),
            Record("finding", (Field("observation", "string", 7), Field("accepted", "boolean", 8),
                               Field("tags", "list of strings", 9)), 6),
        ))
        self.assertEqual(doc.given, (Given("a draft", 11, "report"), Given("a baseline", 12),
                                     Given("previous results", 13, "list of findings")))
        self.assertEqual(doc.body, (Return(14, "the draft"),))

    def test_record_diagnostics(self):
        for source, line in [
            ("a report is,\nreturn", 1),
            ("a report is,\n    a title\nreturn", 2),
            ("a report is,\n    a title (string)\n    score (number)\nreturn", 2),
            ("a report is,\n    a title (string),\n    title (number)\nreturn", 3),
            ("a report is,\n    results (list of findings)\nreturn", 2),
            ("a report is,\n    score (number)\na report is,\n    title (string)\nreturn", 3),
            ("an item is,\n\tname (string)\nreturn", 2),
            ("a string is,\n    name (string)\nreturn", 1),
            ("given a draft (unknown)\nreturn", 1),
            ("given (number)\nreturn", 1),
            ("given data\na report is,\n    title (string)\nreturn", 2),
            ("if active,\n    a report is,\n        title (string)\nreturn", 2),
        ]:
            with self.subTest(source=source), self.assertRaises(ParseError) as caught:
                parse(source)
            self.assertEqual(caught.exception.line, line)

    def test_sequential_document(self):
        source = "given a baseline\r\ngiven café data\r\n  \r\nask if α  changed  \r\nrecord it"
        expected = Document(
            (Given("a baseline", 1), Given("café data", 2)),
            (Action("ask if α  changed", 4), Action("record it", 5)),
        )
        self.assertEqual(parse(source), expected)
        self.assertEqual(parse(source + "\r\n"), expected)

    def test_ordinary_text(self):
        for action in ("returning samples", "write: two words", "check <input> & output",
                       "observe while waiting", "whileaway", "continued sampling", "ask whether to continue"):
            with self.subTest(action=action):
                self.assertEqual(parse(action), Document((), (Action(action, 1),)))

    def test_nested_if_and_dedent(self):
        source = (
            "given a baseline\r\nif result: α  changed,\r\n\r\n"
            "    if the sample is large,\r\n        record it\r\n"
            "    compare the measurements\r\nif more data exists,\r\n    inspect it\r\nfinish"
        )
        self.assertEqual(parse(source), Document((Given("a baseline", 1),), (
            If("result: α  changed", 2, (
                If("the sample is large", 4, (Action("record it", 5),)),
                Action("compare the measurements", 6),
            )),
            If("more data exists", 7, (Action("inspect it", 8),)),
            Action("finish", 9),
        )))

    def test_loop_scope(self):
        source = (
            "while samples remain,\n    read the sample\n    if the sample is incomplete,\n"
            "        while readings are missing,\n            collect a reading\n"
            "    store the sample\nreport the results"
        )
        self.assertEqual(parse(source).body, (
            While("samples remain", 1, (
                Action("read the sample", 2),
                If("the sample is incomplete", 3, (
                    While("readings are missing", 4, (Action("collect a reading", 5),)),
                )),
                Action("store the sample", 6),
            )),
            Action("report the results", 7),
        ))

    def test_otherwise_binds_at_matching_indentation(self):
        source = (
            "while active,\n    if ready,\n        if empty,\n            leave\n"
            "        otherwise,\n            inspect it\n\n    otherwise,\n        leave\n"
            "    record the result\nfinish"
        )
        loop, finish = parse(source).body
        self.assertEqual(loop.body, (
            If("ready", 2, (
                If("empty", 3, (Leave(4, 1),), Otherwise(5, (Action("inspect it", 6),))),
            ), Otherwise(8, (Leave(9, 1),))),
            Action("record the result", 10),
        ))
        self.assertEqual(finish, Action("finish", 11))

    def test_for_each_preserves_item_and_resolves_loop_controls(self):
        source = (
            "for each sample in the batch as sample loop,\n"
            "    while a reading is missing,\n"
            "        if the sample is damaged,\n"
            "            continue the sample loop\n"
            "        leave\n"
            "    record the reading\n"
            "for each result,\n    leave"
        )
        self.assertEqual(parse(source).body, (
            ForEach("sample in the batch", 1, (
                While("a reading is missing", 2, (
                    If("the sample is damaged", 3, (Continue(4, 1, "sample loop"),)),
                    Leave(5, 2),
                )),
                Action("record the reading", 6),
            ), "sample loop"),
            ForEach("result", 7, (Leave(8, 7),)),
        ))

    def test_guarded_or_chain_in_a_named_loop(self):
        source = (
            "while unstable as sample loop,\n"
            "    if missing or invalid,\n        collect a sample\n"
            "    or if stale, noisy, or incomplete,\n        continue the sample loop\n"
            "    or if redundant,\n        if confirmed,\n            leave\n"
            "        otherwise,\n            recheck\n"
            "    otherwise,\n        record the result\nfinish"
        )
        loop, finish = parse(source).body
        self.assertEqual(loop, While("unstable", 1, (
            If("missing or invalid", 2, (Action("collect a sample", 3),),
               Otherwise(11, (Action("record the result", 12),)), (
                   Or("stale, noisy, or incomplete", 4, (Continue(5, 1, "sample loop"),)),
                   Or("redundant", 6, (If("confirmed", 7, (Leave(8, 1),),
                                          Otherwise(9, (Action("recheck", 10),))),)),
               )),
        ), "sample loop"))
        self.assertEqual(finish, Action("finish", 13))

    def test_only_commas_open_blocks(self):
        for header in ("if ready", "while active", "for each sample", "or if stale", "otherwise"):
            prefix = "if missing,\n    collect\n" if header.startswith("o") else ""
            with self.subTest(header=header), self.assertRaisesRegex(ParseError, "final colon with a comma") as caught:
                parse(prefix + header + ":\n    wait")
            self.assertEqual(caught.exception.column, len(header) + 1)

    def test_alternative_requires_or_if_and_a_condition(self):
        for header, column in [("or,", 3), ("or stale,", 3), ("or iff stale,", 3), ("or if,", 6)]:
            with self.subTest(header=header), self.assertRaisesRegex(ParseError, "or if") as caught:
                parse(f"if ready,\n    act\n{header}\n    wait")
            self.assertEqual((caught.exception.line, caught.exception.column), (3, column))

    def test_diagnostics(self):
        for source, location in [
            ("", (1, 1)),
            ("given x", (1, 8)),
            ("given", (1, 6)),
            ("given:x", (1, 6)),
            ("do work\ngiven more", (2, 1)),
            ("\n    nested", (2, 5)),
            ("\ttab", (1, 1)),
            ("repeat:", (1, 7)),
            ("if x", (1, 5)),
            ("for each,", (1, 9)),
            ("for each sample", (1, 16)),
            ("for each sample,\nfinish", (1, 16)),
            ("for each sample as sample loop,\n    while active as sample loop,\n        leave", (2, 5)),
            ("until stable,\n    collect a sample", (2, 5)),
            ("or if ready,\n    wait", (1, 1)),
            ("if ready,\n    act\notherwise,\n    wait\nor if later,", (5, 1)),
            ("if ready,\n    act\nor if later,\nfinish", (3, 12)),
            ("if ready,\n    act\nrecord it\notherwise,", (4, 1)),
            ("if ,", (1, 3)),
            ("if x,\n\n", (1, 5)),
            ("if x,\nfinish", (1, 5)),
            ("if x,\n   too shallow", (2, 4)),
            ("if x,\n        too deep", (2, 9)),
            ("if x,\n    given a baseline", (2, 5)),
            ("if x,\n    if y,\nfinish", (2, 9)),
            ("if x,\n    do work\n    otherwise,", (3, 5)),
            ("otherwise,\n    finish", (1, 1)),
            ("if x,\n    work\notherwise", (3, 10)),
            ("if x,\n    work\notherwise if y,", (3, 10)),
            ("if x,\n    work\notherwise,\n", (3, 10)),
            ("if x,\n    work\notherwise,\n    wait\notherwise,", (5, 1)),
            ("if x,\n    work\nwait\notherwise,", (4, 1)),
            ("while x,\n    work\notherwise,", (3, 1)),
            ("while x", (1, 8)),
            ("while,", (1, 6)),
            ("while x,\n\n", (1, 8)),
            ("while x,\nfinish", (1, 8)),
            ("while x,\n  finish", (2, 3)),
            ("while x,\n    leave the x loop", (2, 5)),
            ("while x,\n    leave repairs", (2, 5)),
            ("while x as test loop,\n    while y as test loop,\n        leave", (2, 5)),
            ("while x as test loop,\n    leave\nleave the test loop", (3, 1)),
            ("leave", (1, 1)),
            ("continue", (1, 1)),
            ("return:", (1, 7)),
            ("return:value", (1, 7)),
            ("return the result:", (1, 18)),
            ("return\n    another step", (2, 5)),
            ("while x,\n    continue repairs", (2, 5)),
            ("while x,\n    continue:", (2, 5)),
            ("while x as test loop,\n    continue the wrong loop", (2, 5)),
            ("while x as test loop,\n    continue\ncontinue the test loop", (3, 1)),
        ]:
            with self.subTest(source=source), self.assertRaises(ParseError) as caught:
                parse(source)
            self.assertEqual((caught.exception.line, caught.exception.column), location)

    def test_nested_exit_targets(self):
        source = (
            "while active as experiment loop,\n"
            "    while repairs remain as repair loop,\n"
            "        if no change,\n            leave\n"
            "        leave the experiment loop\n"
            "while retries remain as repair loop,\n    leave the repair loop"
        )
        outer, sibling = parse(source).body
        inner, = outer.body
        conditional, named_exit = inner.body
        self.assertEqual((outer.condition, outer.name), ("active", "experiment loop"))
        self.assertEqual(conditional.body, (Leave(4, 2),))
        self.assertEqual(named_exit, Leave(5, 1, "experiment loop"))
        self.assertEqual(sibling.body, (Leave(7, 6, "repair loop"),))

    def test_spec_grammar_matches_editor(self):
        root = Path(__file__).resolve().parents[1]
        spec = (root / "SPEC.md").read_text()
        grammar = spec.split("```ebnf\n", 1)[1].split("```", 1)[0]
        self.assertEqual(grammar, (root / "viewer/spe.ebnf").read_text())

    def test_reference_procedure(self):
        spec = (Path(__file__).resolve().parents[1] / "SPEC.md").read_text()
        section = spec.split("## Reference procedure\n", 1)[1]
        source = section.split("```text\n", 1)[1].split("\n```", 1)[0]
        outer, = parse(source).body
        exits = [node.body[0] for node in outer.body if isinstance(node, If)]
        self.assertEqual(len(exits), 2)
        for node in exits:
            self.assertIsInstance(node, Leave)
            self.assertEqual((node.name, node.target_line), (None, outer.line))

    def test_continue_targets(self):
        source = (
            "while active as experiment loop,\n"
            "    while repairs remain,\n"
            "        if retryable,\n            continue\n"
            "        otherwise,\n            continue the experiment loop\n"
            "        record skipped result\n"
            "    record completed repairs"
        )
        outer, = parse(source).body
        inner, completed = outer.body
        branch, skipped = inner.body
        self.assertEqual(branch.body, (Continue(4, 2),))
        self.assertEqual(branch.otherwise.body, (Continue(6, 1, "experiment loop"),))
        self.assertEqual((skipped.line, completed.line), (7, 8))

    def test_return_preserves_result_and_unreachable_source(self):
        self.assertEqual(parse("return").body, (Return(1),))
        source = "while active,\r\n    if ready,\r\n        return\tresult: α  β  \r\n        skipped\r\nreturn"
        loop, final = parse(source).body
        branch, = loop.body
        self.assertEqual(branch.body, (Return(3, "result: α  β"), Action("skipped", 4)))
        self.assertEqual(final, Return(5))
