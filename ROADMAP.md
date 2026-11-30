# SPE implementation roadmap

This is the original development plan. For the implemented language, see the [SPE v0 specification](SPEC.md).

### 1. Objective

Develop a lightweight, text-based notation for describing procedures, algorithms, and agentic workflows in structured natural language.

The notation must be readable by humans and language models, deterministically parsable, and convertible into BPMN process diagrams.

The language draws inspiration from:

- **ASD-STE100:** Simplified Technical English.
- **Gherkin:** Declarative, natural-language specifications.
- **Python:** Indentation-based control flow.
- **BPMN 2.0:** Standard process modeling semantics.

SPE is the canonical source format. BPMN is a generated representation.

### 2. Scope

Implement three components in order:

1. Language specification and grammar.
2. Parser and abstract syntax tree.
3. BPMN compiler and visualizer.

Do not implement workflow execution, LLM integration, condition evaluation, or agent orchestration in this version.

Natural-language instructions and conditions must remain opaque to the parser.

### 3. Reference procedure

Use the [reference procedure in the v0 specification](SPEC.md#reference-procedure) for integration testing.

---

# Milestone 1: Language specification

## Task 1.1 — Define the writing standard

Create `docs/style-guide.md`.

Define the following conventions:

- Use Simplified Technical English as the writing baseline.
- Use natural-language instructions.
- Start actions with imperative verbs.
- Prefer one action per instruction.
- Prefer instructions of 20 words or fewer.
- Use consistent terminology.
- Use lowercase control-flow keywords.
- Use four spaces for each indentation level.
- Use a comma to introduce a block.
- Use blank lines to separate logical groups.
- Avoid programming syntax when natural language is sufficient.

Distinguish between syntactic requirements and stylistic recommendations.

The parser must enforce syntax but must not enforce English vocabulary, sentence length, or grammatical correctness.

## Task 1.2 — Define the language constructs

Create `docs/language-specification.md`.

Support the following constructs:

| Construct | Semantics |
|---|---|
| `given` | Establish initial context |
| action | Perform an activity |
| `while` | Repeat while a condition is true |
| `for each` | Repeat for each item in a collection |
| `if` | Evaluate a condition |
| `or if` | Test another condition when earlier conditions are false |
| `otherwise` | Select the final fallback when every condition is false |
| `leave` | Exit an enclosing loop |
| `continue` | Start the next iteration |
| `return` | Terminate the procedure |

Document the syntax, scope, semantics, and examples of each construct.

### Initial context

```text
given a research question
given an experiment budget
```

### Sequential actions

```text
prepare the experiment
run the experiment
record the result
```

### Conditional branches

```text
if the experiment succeeded,
    record the measurements
otherwise,
    record the error
```

### Loops

```text
while experiments remain,
    run the experiment
    record the result
```

### Iteration

```text
for each experiment in the experiment history,
    inspect the measurements
    record any anomalies
```

### Termination

```text
if the evidence is sufficient,
    return the findings
```

## Task 1.3 — Define loop identification and resolution

Determine how `leave` and `continue` identify their target loops.

Support an implicit reference to the nearest enclosing loop:

```text
while experiments remain,
    run the experiment

    if the experiment succeeded,
        leave
```

Support explicit loop identifiers for nested loops:

```text
while experiments remain as experiment loop,
    while repairs remain,
        repair the experiment

        if the experiment cannot be repaired,
            leave the experiment loop
```

The current grammar uses explicit loop names for named exits. See the scope
rules at the top of this specification.

## Task 1.4 — Define multiline instructions

Support natural-language instructions that span multiple physical lines.

Example:

```text
ask the model what the measurements show against the baseline
    and whether a follow-up would help answer the question
```

Distinguish a continuation line from a nested statement block.

A statement that does not introduce a block may accept indented continuation lines. A recognized block header ending with a comma introduces a statement block.

Define how continuation lines are normalized into a single instruction.

## Task 1.5 — Write the formal grammar

Create `grammar/spe.lark` and document the grammar in EBNF.

Use the following as a conceptual starting point:

```ebnf
document      = { given }, block ;

given         = "given", text, NEWLINE ;

block         = statement, { statement } ;

statement     = action
              | while_loop
              | for_each_loop
              | if_branch
              | leave
              | continue
              | return ;

action        = text, NEWLINE,
                [ continuation ] ;

while_loop    = "while", text, ",",
                NEWLINE, INDENT, block, DEDENT ;

for_each_loop = "for each", text, ",",
                NEWLINE, INDENT, block, DEDENT ;

if_branch     = "if", text, ",",
                NEWLINE, INDENT, block, DEDENT,
                { or_if }, [ fallback ] ;

or_if    = "or if", text, ",", NEWLINE, INDENT, block, DEDENT ;
fallback      = "otherwise", ",",
                NEWLINE, INDENT, block, DEDENT ;

leave         = "leave", [ text ], NEWLINE ;

continue      = "continue", [ text ], NEWLINE ;

return        = "return", [ text ], NEWLINE ;
```

This is an initial grammar, not a complete lexer specification.

Resolve keyword boundaries, indentation, blank lines, continuation lines, and loop identifiers.

### Acceptance criteria

- The language specification defines every supported construct.
- Each construct has valid and invalid examples.
- The grammar is deterministic.
- Natural-language content does not require semantic interpretation.
- The reference procedure can be represented without changing its intended behavior.

---

# Milestone 2: Parser

## Task 2.1 — Initialize the project

Use Python 3.12 or later.

Use Lark for grammar parsing and pytest for testing.

Suggested repository structure:

```text
spe/
    pyproject.toml
    README.md

    grammar/
        spe.lark

    docs/
        style-guide.md
        language-specification.md

    src/
        spe/
            __init__.py
            ast.py
            parser.py
            validation.py
            errors.py
            cli.py
            bpmn/
                compiler.py
                layout.py

    examples/
        experimentation.spe
        conditionals.spe
        nested-loops.spe

    tests/
        test_parser.py
        test_validation.py
        test_bpmn.py

    viewer/
```

Do not introduce a database, web framework, or external service.

## Task 2.2 — Define the abstract syntax tree

Implement typed Python dataclasses representing the language constructs.

Required node types:

```text
Document
Given
Action
While
ForEach
If
Leave
Continue
Return
```

A document contains initial context and an ordered sequence of statements.

Control-flow nodes contain nested statements.

Every node must retain its source location.

An example representation of a parsed document:

```json
{
  "type": "document",
  "given": [
    {
      "type": "given",
      "text": "an experiment budget"
    }
  ],
  "body": [
    {
      "type": "while",
      "condition": "experiments remain",
      "body": [
        {
          "type": "action",
          "text": "run the experiment"
        },
        {
          "type": "action",
          "text": "record the result"
        },
        {
          "type": "if",
          "condition": "the experiment succeeded",
          "body": [
            {
              "type": "leave"
            }
          ]
        }
      ]
    }
  ]
}
```

The JSON example omits source locations for readability.

## Task 2.3 — Implement lexical analysis and indentation

Support:

- Four-space indentation.
- Nested blocks.
- Blank lines.
- Multiline instructions.
- Windows and Unix line endings.
- Files with or without a final newline.
- Reserved control-flow keywords.

Recognize keywords only at valid statement boundaries.

For example:

```text
ask the model if another experiment would help
```

This is an action, not an `if` statement.

## Task 2.4 — Implement the parser

Expose a minimal public API:

```python
from spe import parse

document = parse(source)
```

The parser must:

- Parse initial context.
- Parse sequential instructions.
- Parse nested control structures.
- Preserve natural-language text.
- Produce typed AST nodes.
- Retain source locations.
- Report syntax errors.

Do not call an LLM during parsing.

## Task 2.5 — Implement structural validation

Validate the parsed AST.

Detect:

- Empty control-flow blocks.
- Invalid indentation.
- Missing block delimiters.
- Misplaced `or if` branches, including branches after a fallback.
- `leave` outside a loop.
- `continue` outside a loop.
- Invalid or ambiguous loop references.
- Misplaced `given` statements.

Resolve loop references before BPMN compilation.

Do not evaluate natural-language conditions.

## Task 2.6 — Implement diagnostics

Errors must include:

- Filename, if available.
- Line number.
- Column number.
- Error description.
- Relevant source text.

Example:

```text
experiment.spe:12:5

    leave the repair loop
    ^

No enclosing loop named "repair loop" exists.
```

## Task 2.7 — Implement AST serialization

Support JSON serialization for inspection, debugging, and future integrations.

Expose a command-line interface:

```bash
spe validate experimentation.spe
spe parse experimentation.spe
spe parse experimentation.spe --output ast.json
```

## Task 2.8 — Write parser tests

Test every grammar construct independently.

Include tests for:

- Sequential actions.
- Initial context.
- Conditional branches.
- Nested conditions.
- Nested loops.
- Loop termination.
- Explicit loop references.
- Multiline instructions.
- Unicode text.
- Invalid syntax.
- Source locations.

Add the complete reference procedure as an integration fixture.

### Acceptance criteria

- All valid examples parse into the expected AST.
- Invalid examples produce actionable diagnostics.
- The parser resolves control-flow scope deterministically.
- Parsing requires no external services or model inference.
- The AST can be serialized as JSON.

---

# Milestone 3: BPMN compiler

## Task 3.1 — Define the SPE-to-BPMN mapping

Create `docs/bpmn-mapping.md`.

| SPE construct | BPMN representation |
|---|---|
| Document | Process |
| `given` | Process documentation or input data |
| Action | Task |
| Sequential actions | Sequence flows |
| `if` | Exclusive gateway |
| `or if` | Next exclusive gateway for a guarded branch |
| `otherwise` | Fallback path |
| `while` | Exclusive gateway and backward flow |
| `for each` | Sequential multi-instance subprocess |
| `leave` | Flow to the target loop exit |
| `continue` | Flow to the target loop's next iteration |
| `return` | End event |

Preserve the natural-language text as task names and gateway conditions.

The BPMN representation is descriptive, not executable.

## Task 3.2 — Generate the control-flow graph

Compile the validated AST into an intermediate control-flow graph.

Represent:

- Start nodes.
- End nodes.
- Activities.
- Decision gateways.
- Merge gateways.
- Sequence flows.
- Loop entry points.
- Loop exit points.

Resolve all `leave`, `continue`, and `return` statements into graph connections.

Example:

```text
while experiments remain,
    run the experiment

    if the experiment succeeded,
        leave

    record the error
```

The resulting graph must preserve:

- The condition evaluated before each iteration.
- The exit when the loop condition is false.
- The immediate exit when the experiment succeeds.
- The backward flow after recording the error.

## Task 3.3 — Generate BPMN 2.0 XML

Compile the control-flow graph into BPMN XML.

Support standard BPMN elements:

- `bpmn:definitions`
- `bpmn:process`
- `bpmn:startEvent`
- `bpmn:endEvent`
- `bpmn:task`
- `bpmn:exclusiveGateway`
- `bpmn:sequenceFlow`
- `bpmn:subProcess`

Requirements:

- Generate unique, deterministic element identifiers.
- Preserve task descriptions.
- Preserve gateway conditions as natural-language labels.
- Include initial context as process documentation.
- Set `isExecutable` to false.
- Escape XML content correctly.
- Produce standards-compliant BPMN XML.

Expose a public API:

```python
from spe import parse
from spe.bpmn import compile_bpmn

document = parse(source)
xml = compile_bpmn(document)
```

Expose a CLI command:

```bash
spe compile experimentation.spe --output experimentation.bpmn
```

## Task 3.4 — Implement diagram layout

Generate BPMN Diagram Interchange information.

Include:

- `bpmndi:BPMNDiagram`
- `bpmndi:BPMNPlane`
- `bpmndi:BPMNShape`
- `bpmndi:BPMNEdge`
- Node bounds.
- Edge waypoints.

Use an existing automatic layout library where practical.

Evaluate `bpmn-auto-layout` before implementing a custom layout algorithm.

Prioritize:

- Consistent process direction.
- Readable task labels.
- Clear conditional branches.
- Visible backward loop connections.
- Minimal edge crossings.
- No overlapping activities.

## Task 3.5 — Validate generated BPMN

Test that:

- Generated XML is well formed.
- BPMN elements conform to the BPMN 2.0 schema.
- Sequence flows reference existing elements.
- Diagram elements reference existing BPMN elements.
- All reachable process paths have valid successors or termination.
- Loop exits and continuation paths target the correct locations.

Use standard BPMN tooling to verify interoperability.

### Acceptance criteria

- The reference procedure compiles into BPMN XML.
- Nested loops and conditional branches have correct graph semantics.
- The generated BPMN can be imported into a standard BPMN viewer.
- Identical SPE input produces identical BPMN output.
- No LLM is required during compilation.

---

# Milestone 4: Visualizer

## Task 4.1 — Initialize the visualizer

Create a lightweight browser-based application using:

- TypeScript.
- Vite.
- `bpmn-js`.

Use existing BPMN rendering components. Do not develop a custom diagram rendering engine.

## Task 4.2 — Implement the interface

Create a split-screen interface.

The left panel contains the SPE source.

The right panel contains the generated BPMN diagram.

Support:

- Source editing.
- Diagram rendering.
- Zooming and panning.
- Fit diagram to viewport.
- Parser diagnostics.
- Example loading.
- BPMN XML export.
- SVG export.

The SPE source remains authoritative.

Do not support editing BPMN diagrams or converting diagram edits back into SPE in the MVP.

## Task 4.3 — Connect the compiler

Expose the Python parser and compiler through a minimal local HTTP interface.

Example request:

```http
POST /compile
Content-Type: application/json
```

```json
{
  "source": "while experiments remain,\n    run the experiment"
}
```

Example response:

```json
{
  "bpmn": "...",
  "diagnostics": []
}
```

When compilation fails, return structured diagnostics.

Do not replace the last valid diagram with a partially compiled diagram.

## Task 4.4 — Implement source-to-diagram navigation

Preserve the association between AST source locations and generated BPMN identifiers.

When the user selects a BPMN activity, highlight the corresponding SPE instruction.

When the user selects an SPE instruction, highlight the corresponding BPMN activity when one exists.

Account for constructs that generate multiple BPMN elements.

## Task 4.5 — Implement live compilation

Recompile the source after edits with a short debounce interval.

Display syntax errors without interrupting source editing.

Retain the last valid diagram until the source becomes valid again.

### Acceptance criteria

- A user can paste an SPE procedure and visualize it.
- Valid source changes update the diagram.
- Invalid source changes display useful diagnostics.
- The diagram supports navigation and zoom.
- The generated diagram can be exported as BPMN XML and SVG.
- No external account or service is required.

---

# Milestone 5: Integration and documentation

## Task 5.1 — Create example procedures

Include examples for:

- Iterative experimentation.
- Software defect resolution.
- Business development.
- Data ingestion.
- Autonomous agent decision cycles.
- Nested retry loops.
- Conditional approval workflows.

Use these examples as regression tests.

## Task 5.2 — Document usage

The README must explain:

- What SPE is.
- Its relationship to STE, Gherkin, and BPMN.
- Installation.
- Language syntax.
- Python API.
- CLI usage.
- BPMN compilation.
- Visualizer usage.
- Current limitations.

## Task 5.3 — Run end-to-end verification

Execute the following workflow:

```text
given a valid SPE document

parse the document
validate the abstract syntax tree
generate the control-flow graph
compile the graph into BPMN
validate the BPMN document
render the BPMN diagram
check the diagram against the source procedure
```

## Task 5.4 — Finalize the MVP

Deliver:

- Language specification.
- Style guide.
- Formal grammar.
- Python parser.
- Typed abstract syntax tree.
- Structural validator.
- CLI.
- BPMN compiler.
- Browser-based visualizer.
- Automated tests.
- Example procedures.

---

# Development rules

- Keep the implementation small.
- Do not introduce abstractions without a current requirement.
- Treat SPE as the canonical source.
- Use deterministic parsing and compilation.
- Preserve natural-language instructions.
- Do not infer semantic meaning from instruction text.
- Use existing BPMN tooling wherever possible.
- Keep parsing, validation, compilation, and rendering separate.
- Complete and test each milestone before starting the next.
- Record unresolved language-design decisions in the specification.

# Explicitly out of scope

- Workflow execution.
- LLM-based interpretation.
- Agent orchestration.
- Semantic condition evaluation.
- Strict ASD-STE100 vocabulary validation.
- Variables and formal type systems.
- Parallel execution.
- Distributed execution.
- Persistent workflow state.
- CMMN support.
- Reverse compilation from BPMN to SPE.

These capabilities may be considered after the core notation and compilation pipeline are stable.
