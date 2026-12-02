import unittest
from pathlib import Path

from spe import Action, Continue, Description, Document, Field, ForEach, Function, Given, If, Leave, Or, Otherwise, ParseError, Record, Return, TypeRoot, While, parse


class ParserTests(unittest.TestCase):
    def test_declaration_envelope_and_procedure(self):
        source = """---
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
---
is: function
arguments:
    parameters:
        topic: ResearchTopic
    returns:
        pages: array[integer] | null
id: investigate
---
given a draft
a topic is,
    prose while the scope is open
[investigate the topic](next.spe)"""
        doc = parse(source)
        self.assertEqual(doc.type_root, TypeRoot(2))
        self.assertEqual(doc.records, (Record("ResearchTopic", (Field("body", "string", 10),), 7),))
        self.assertEqual(doc.functions, (Function("investigate", (Field("topic", "ResearchTopic", 16),),
                                                  (Field("pages", "array[integer] | null", 18),), 19),))
        self.assertEqual(doc.given, (Given("a draft", 21),))
        self.assertEqual(doc.descriptions[0].name, "topic")
        self.assertEqual(doc.body[0].target, "next.spe")

    def test_bootstrap_sketches_and_empty_mappings(self):
        bootstrap = "---\nid: type\nis: None\narguments: dict\n---"
        self.assertEqual(parse(bootstrap).type_root, TypeRoot(2))
        doc = parse("---\nid: Draft\nis: type\narguments: {}\n---\n"
                    "---\nid: prepare\nis: function\narguments:\n    returns: {}\n---")
        self.assertEqual(doc.records[0].fields, ())
        self.assertEqual(doc.functions[0], Function("prepare", (), (), 7))

    def test_invalid_declaration_envelopes(self):
        prefix = "---\nid: Thing\n"
        for contents, line in [
            ("is: type", 2),
            ("is: null\narguments: object", 3),
            ("is: unknown\narguments: {}", 3),
            ("is: type\narguments: object", 4),
            ("is: type\narguments:", 4),
            ("is: type\narguments: {}\n    body: string", 5),
            ("is: type\narguments:\n    key: boolean\n    key: string", 6),
            ("is: type\narguments:\n    body: Missing", 5),
            ("is: function\narguments:\n    draft: string", 5),
            ("is: function\narguments:\n    returns:\n    result: object", 5),
            ("is: type\narguments: {}\nid: Again", 5),
            ("is: type\narguments: {}\nextra: bad", 5),
        ]:
            with self.subTest(contents=contents), self.assertRaises(ParseError) as caught:
                parse(prefix + contents + "\n---")
            self.assertEqual(caught.exception.line, line)

    def test_frontmatter_and_ordered_inputs(self):
        source = (
            "---\nfunction: review_draft\nparameters:\n    draft: Report\nreturns:\n"
            "    results: list[Finding]\n---\n\n"
            "---\ntype: Report\ntitle: str\nconfidence_score: Number\nresults: list[Finding]\n---\n"
            "---\ntype: Finding\naccepted: bool\ntags: list[str]\n---\n"
            "given a baseline\ngiven previous results (list[Finding])\nreturn the draft"
        )
        doc = parse(source.replace("\n", "\r\n"))
        self.assertEqual(doc.functions, (
            Function("review_draft", (Field("draft", "Report", 4),),
                     (Field("results", "list[Finding]", 6),), 2),
        ))
        self.assertEqual(doc.records, (
            Record("Report", (Field("title", "str", 11), Field("confidence_score", "Number", 12),
                              Field("results", "list[Finding]", 13)), 10),
            Record("Finding", (Field("accepted", "bool", 17), Field("tags", "list[str]", 18)), 16),
        ))
        self.assertEqual(doc.given, (Given("a baseline", 20), Given("previous results (list[Finding])", 21)))
        self.assertEqual(doc.body, (Return(22, "the draft"),))

    def test_definitions_can_be_sketches_without_a_body(self):
        doc = parse("---\ntype: Draft\n---\n---\nfunction: prepare\n---\n---\nfunction: finish\n---")
        self.assertEqual(doc.body, ())
        self.assertEqual(doc.records, (Record("Draft", (), 2),))
        self.assertEqual(doc.functions, (Function("prepare", (), (), 5), Function("finish", (), (), 8)))

    def test_return_annotation_checks_each_alternative(self):
        prefix = "---\nfunction: select\nreturns:\n    result: "
        suffix = "\n---\n---\ntype: Finding\nclaim: str\n---"
        annotation = "Finding | list[Finding] | None"
        returns = parse(prefix + annotation + suffix).functions[0].returns
        self.assertEqual(returns, (Field("result", annotation, 4),))
        for invalid in ("Finding | Missing", "| Finding", "Finding |", "Finding || None"):
            with self.subTest(invalid=invalid), self.assertRaises(ParseError) as caught:
                parse(prefix + invalid + suffix)
            self.assertEqual(caught.exception.line, 4)

    def test_definition_diagnostics(self):
        for source, line in [
            ("---\ntype: Report\ntitle: str", 1),
            ("---\nclass: Report\n---", 2),
            ("---\ntype: Number\n---", 2),
            ("---\ntype: Report\n title: str\n---", 3),
            ("---\ntype: Report\ntitle:\n---", 3),
            ("---\ntype: Report\ntitle: Report\ntitle: str\n---", 4),
            ("---\ntype: Report\nresults: list[Finding]\n---", 3),
            ("---\ntype: Report\n---\n---\ntype: Report\n---", 5),
            ("---\nfunction: review\n---\n---\nfunction: review\n---", 5),
            ("---\nfunction: review\n    draft: str\n---", 3),
            ("---\nfunction: review\nparameters:\n\tdraft: str\n---", 4),
            ("---\nfunction: review\nreturns:\n    draft: Missing\n---", 4),
            ("---\nfunction: review\nreturns:\n    x: str\n    x: bool\n---", 5),
            ("---\nfunction: review\nreturns:\nreturns:\n---", 4),
            ("given data\n---\ntype: Report\n---", 2),
            ("if active,\n    ---\n    type: Report\n    ---", 2),
            ("a thing is,\n\n", 1),
            ("if ready,\n    a thing is,\n        a draft", 2),
            ("return\nan idea is,\na draft", 2),
        ]:
            with self.subTest(source=source), self.assertRaises(ParseError) as caught:
                parse(source)
            self.assertEqual(caught.exception.line, line)

    def test_given_parentheses_are_prose(self):
        given, = parse("given the sample (before calibration)\nreturn").given
        self.assertEqual(vars(given), {"text": "the sample (before calibration)", "line": 1})

    def test_free_text_descriptions_are_context(self):
        source = ("---\nfunction: inspect\n---\ngiven a draft\n"
                  "an experiment run is,\n"
                  "    name, type: undecided\n\n"
                  "        if this looks like code,\n    return: # literal text\n"
                  "a baseline is,\nthe first run (before calibration)\n"
                  "given a reviewer\n[inspect the draft](inspect.spe)")
        doc = parse(source.replace("\n", "\r\n"))
        self.assertEqual(doc.descriptions, (
            Description("experiment run", "name, type: undecided\n\n    if this looks like code,\nreturn: # literal text", 5),
            Description("baseline", "the first run (before calibration)", 10),
        ))
        self.assertEqual(doc.body, (Action("inspect the draft", 13, "inspect.spe"),))
        self.assertEqual(doc.given, (Given("a draft", 4), Given("a reviewer", 12)))
        self.assertEqual(doc.functions, (Function("inspect", (), (), 2),))
        self.assertEqual(parse("a thing is,\n<arbitrary text>").descriptions,
                         (Description("thing", "<arbitrary text>", 1),))

    def test_sequential_document(self):
        source = "given a baseline\r\ngiven café data\r\n  \r\nask if α  changed  \r\nrecord it"
        expected = Document(
            (Given("a baseline", 1), Given("café data", 2)),
            (Action("ask if α  changed", 4), Action("record it", 5)),
        )
        self.assertEqual(parse(source), expected)
        self.assertEqual(parse(source + "\r\n"), expected)

    def test_ordinary_text(self):
        for action in ("returning samples", "write: two words", "check <input> & output", "check [a] and [b]",
                       "observe while waiting", "whileaway", "continued sampling", "ask whether to continue"):
            with self.subTest(action=action):
                self.assertEqual(parse(action), Document((), (Action(action, 1),)))

    def test_subroutine_links_leave_the_callee_undefined(self):
        path = "../stages/02-01-initialize-study-tree.typed.spe"
        doc = parse(f"for each stage,\n    [initialize the tree]({path})\nreturn the tree")
        self.assertEqual(doc.body[0].body, (Action("initialize the tree", 2, path),))
        for target in ("", "/root.spe", "https://example.org/x.spe", r"..\remote.spe", "data.json"):
            with self.subTest(target=target), self.assertRaisesRegex(ParseError, "relative .spe"):
                parse(f"[visit]({target})")
        with self.assertRaisesRegex(ParseError, "description"):
            parse("[](nested.spe)")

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
