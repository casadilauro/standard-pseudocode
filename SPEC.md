# Structured Procedural English v0

Structured Procedural English (SPE) describes a procedure as one instruction per line. The keywords and indentation determine control flow. Actions, conditions, item descriptions, and results are opaque text. This specification covers the language, its source AST, and its control-flow diagram. Jump to the [complete EBNF grammar](#complete-ebnf-grammar).

## A procedure in v0

```text
given a batch of samples
given a baseline

for each sample in the batch,
    if the sample is incomplete,
        continue
    or if the sample is contaminated,
        leave
    otherwise,
        compare the sample with the baseline
record the findings
```

An incomplete sample advances to the next sample. A contaminated sample ends the loop. All other samples reach the comparison. An empty batch, an exhausted batch, and an early exit all reach the same `record the findings` instruction. Finishing that step reaches the implicit return.

## Source and syntax

- A document starts with optional imports and YAML frontmatter for types and functions. Top-level `given` lines and prose descriptions can follow in any order, before the steps. A document must contain an import, a frontmatter definition, a prose description, or a procedural statement.
- Use LF or CRLF between physical lines. The final newline is optional. Blank lines within a multiline description are preserved. Elsewhere blank lines and trailing whitespace are ignored. Source line numbers include blank lines.
- Start at column 1. A control-flow header ends with a comma and opens a nonempty body exactly four spaces deeper. A dedent closes one or more blocks. End of input closes all open blocks. Tabs are invalid in indentation.
- Keywords are lowercase and match at the start of the instruction, after indentation, when followed by whitespace, a comma, a colon, or end of line. The two-word keywords are `or if` and `for each`. A bare `or` in keyword position is invalid. Write `otherwise,` for the fallback.
- Free text extends to the end of its line or to a header’s final comma. Preserve internal spacing, punctuation, and case. A final colon is invalid. For example, `record result: pending` is an action, and `if the sample is small, stale, or incomplete,` has one condition.
- An ordinary action occupies one line. In `ask if another comparison would help`, the embedded `if` belongs to the action text. One imperative per action is a writing convention.

## Complete EBNF grammar

The editor’s **Grammar** tab displays the [standalone EBNF file](viewer/spe.ebnf).

```ebnf
(* Structured Procedural English v0 *)
document  = { import | definition }, { given | description }, [ block ] ;
import    = "import", whitespace, name, EOL ;
definition = fence, entry, entry, entry, fence ;
fence     = "---", EOL ;
entry     = "id:", spaces, name, EOL | "is:", spaces, kind, EOL | arguments ;
kind      = "null" | "type" | "function" ;
arguments = "arguments:", ( spaces, ( "object" | "{}" ), EOL | EOL, members ) ;
members   = record_field, { record_field } | section, { section } ;
record_field = "    ", field ;
section   = "    ", ( "parameters:" | "returns:" ),
            ( spaces, "{}", EOL | EOL, signature_field, { signature_field } ) ;
signature_field = "        ", field ;
field     = name, ":", spaces, type_name, EOL ;
name      = ? ASCII letter or underscore, then zero or more ASCII letters, digits, or underscores ? ;
spaces    = " ", { " " } ;
given     = "given", whitespace, text, EOL ;
description = ( "a " | "an " ), subject, " is,", EOL, prose ;
subject   = ? nonblank name up to the final " is," ? ;
prose     = ? one flush-left line, or lines indented four spaces with optional internal blank lines ? ;
type_name = member, { [ whitespace ], "|", [ whitespace ], member } ;
member    = element | "array[", element, "]" ;
element   = name | name, ".", name ;
block     = statement, { statement } ;
statement = action | if_block | loop | loop_control | return ;
action    = ( link | text ), EOL ;
link      = "[", label, "](", spe_path, ")" ;
label     = ? nonblank text without square brackets ? ;
spe_path  = ? relative .spe path using forward slashes, without control characters, parentheses, backslash, colon, question mark, hash or surrounding whitespace ? ;
if_block  = "if", whitespace, condition, suite, { or_if }, [ fallback ] ;
or_if = "or if", whitespace, condition, suite ;
fallback  = "otherwise", [ whitespace ], suite ;
loop      = ( "while", whitespace, condition | "for each", whitespace, item ), [ " as ", loop_name ], suite ;
item      = ? nonempty item description, e.g. "sample" or "sample in the batch" ? ;
suite     = ",", EOL, INDENT, block, DEDENT ;
loop_control = ( "leave" | "continue" ), [ " the ", loop_name ], EOL ;
return       = "return", [ whitespace, text ], EOL ;
loop_name  = identifier, " loop" ;
identifier = ? lowercase ASCII letter followed by zero or more lowercase letters, digits, or hyphens ? ;

whitespace = ? one or more whitespace characters within a line ? ;
text       = ? nonempty line content starting in a non-whitespace character ? ;
condition  = ? nonempty text up to the final comma, trimmed at both ends ? ;
EOL        = ? LF, CRLF, or end of input ? ;

(* A document needs at least one import, definition, description or statement.
   Description bodies are literal text. Remove the four-space margin of a
   multiline body and preserve its internal line breaks and indentation.
   Elsewhere ignore blank lines and trailing whitespace.
   Start at column 1. INDENT adds four leading spaces after a block
   header. Each DEDENT removes one level, including at end of input. *)

(* Each definition has exactly one id, is and arguments entry in any order.
   The built-in type root has id type, is null and arguments object.
   An is: type mapping contains record fields. An is: function mapping
   contains at most one parameters and one returns section.
   Use {} for an empty mapping. Names are case-sensitive.
   Primitives are string, number, integer, object, array, boolean and null.
   An unqualified type names a primitive or local record. A qualified type
   names an imported module and a record declared in that module's .spe file.
   A whole-line subroutine link takes precedence over action text. Its target
   is relative to the containing file and may be defined later. *)

(* Use comma-ended headers and "otherwise," for the fallback.
   Test "if" and "or if" conditions in order, taking the first match.
   While tests before each iteration and enters on true.
   For each takes the next item on each visit and exits when none remain. *)

(* A matching trailing " as <identifier> loop" in a loop header
   is its name and is excluded from the condition or item description.
   Bare leave and continue target the nearest enclosing loop.
   A named form targets an enclosing loop with that exact name.
   Leave exits the loop. Continue starts the next iteration.
   Nested loops must have distinct names when named. *)

(* At the start of a line, a keyword followed by whitespace,
   a comma, a colon, or end of line takes precedence over action text.
   Bare "or" in keyword position is invalid. A line cannot end in a colon. *)
```

## Type and function definitions

Each declaration is a YAML mapping between two `---` lines at column 1. Its three keys may appear in any order. The `id` names the declaration, `is` identifies its kind, and `arguments` supplies the mapping that kind expects. SPE reads the mapping syntax shown here, with four spaces per level. Write `{}` for an empty mapping.

```text
---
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
id: review_topic
is: function
arguments:
    parameters:
        topic: ResearchTopic
    returns:
        findings: array[string]
---

given a baseline
compare the topic with the baseline
return the findings
```

The first block spells out the built-in type root. Its parent is YAML null and it accepts an object of field declarations. This block is optional. Every document can declare records with `is: type` and signatures with `is: function`. In a record, each argument names a field and its annotation. In a function, `parameters` and `returns` are optional mappings of named annotations.

Start a sketch with `arguments: {}` and fill it in as details settle. A declaration can stand alone. The procedure, `given` context, and `a … is,` descriptions below the frontmatter use ordinary SPE.

Identifiers and field names match `[A-Za-z_][A-Za-z0-9_]*` and are case-sensitive. Each declaration ID is unique in its file. Built-in kinds, primitive names, and their accepted aliases are reserved IDs. Each mapping has unique keys. A record can have fields called `id`, `type`, `is`, or `arguments`.

### Field annotations

| SPE primitive | Accepted JSON values |
| --- | --- |
| `string` | Text |
| `number` | Any JSON number |
| `integer` | Numbers with an integral value |
| `object` | Objects with arbitrary string keys and JSON values |
| `array` | Arrays with arbitrary JSON elements |
| `boolean` | `true` or `false` |
| `null` | The JSON null value |

A field can also name a local record (including one declared later), an imported record such as `types.ResearchTopic`, or a homogeneous array such as `array[types.ResearchTopic]`. Separate alternatives with `|`, as in `ExperimentNode | null`. Every declared record field is required. A nullable field can hold null and its key must still be present. Additional object properties are allowed. The primitive vocabulary and object semantics follow [JSON Schema types](https://json-schema.org/understanding-json-schema/reference/type) and [object properties](https://json-schema.org/understanding-json-schema/reference/object).

Existing documents can still use the earlier `type: Name` and `function: name` headers. The parser also accepts `str`, `Number`, `dict`, `list`, `bool`, and `None` for `string`, `number`, `object`, `array`, `boolean`, and `null`, respectively, including `list[T]` for `array[T]`.

### JSON Schema export

Save the example above as `topic.spe` and run `python3 -m spe_schema topic.spe ResearchTopic`. The output is a JSON Schema for values of that record.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ResearchTopic",
  "type": "object",
  "properties": {"body": {"type": "string"}},
  "required": ["body"]
}
```

The exporter translates `array[T]` into an array with an `items` schema and a union into `anyOf`. It includes referenced records in `$defs`, resolves imported fields in their declaring module, and uses `$ref` for recursion. The resulting file can serve as input to a Pydantic model generator. [JSON Schema references and definitions](https://json-schema.org/understanding-json-schema/structuring)

## Importing types

Write `import types` at column 1 to load `types.spe` from the directory containing the current file. Imports can appear before, between, or after the frontmatter blocks, ahead of the first `given`, description, or step. Use one identifier per import.

An annotation such as `types.ExperimentNode` refers to the record with `id: ExperimentNode` in that file. Qualified names work in fields, parameters, returns, lists, and unions. Unqualified names resolve to local records or primitives. A module exports its own records, and resolves their fields using its own imports. Missing modules, unknown types, duplicate imports, and import cycles are parse errors. Subroutine links still refer to procedures independently of type imports.

## Prose descriptions

```text
given the first batch of samples
a baseline is,
the reading taken before calibration

an acceptable sample is,
    A sample with a legible label.
    If the label is damaged, the reviewer decides.

compare each acceptable sample with the baseline
```

Write `a <name> is,` or `an <name> is,` at the top level before the steps. The next nonblank line supplies the description. A flush-left line is the entire description. Four leading spaces open a multiline description that extends to the next dedent. Internal blank lines and extra indentation are part of its text. Colons, parentheses and words like `if` and `return` are literal inside a description.

Studio shows descriptions and givens in source order above the diagram steps. A description can stand alone in a draft. As fields become known, write them under `arguments` in the frontmatter and keep the open details in prose below it.

## Linked subroutines

```text
[initialize the preliminary investigation tree with an empty root](02-01-initialize-study-tree.typed.spe)
for each stage,
    [search the stage tree](stages/search.spe)
return the experiment log
```

Write a subroutine link as a whole action line at any statement indentation. Its label describes the step, and its path identifies a `.spe` file relative to the containing file. A `.typed.spe` file uses the same grammar. Parsing each file independently lets a caller refer to an unwritten subroutine. A linked action has the same successor as a plain action. Opening its diagram node in Studio lets the reader inspect the subroutine.

## Control flow

| Source form | Meaning |
| --- | --- |
| `if <condition>,` | Test the condition. On Yes, take its body. On No, try the next alternative. |
| `or if <condition>,` | Test this condition only if all earlier conditions failed. |
| `otherwise,` | Take this body when all conditions in the chain failed. |
| `while <condition>,` | Test before each iteration. Yes enters the body. No exits the loop. |
| `for each <item description>,` | Take the next item and enter the body. Exit when no items remain. An empty collection skips the body. |
| `leave` | Jump to the continuation immediately after the target loop. |
| `continue` | Skip the rest of the iteration. Recheck the target `while` condition or advance to the next `for each` item. |
| `return` or `return <result>` | End the entire procedure immediately on this path, optionally with the given result text. |

An `if` can have zero or more `or if` branches and one optional final `otherwise`. The alternatives must immediately follow their chain at the same indentation, allowing blank lines. Only the first matching body runs. A completed branch rejoins the sequence after the chain. If every condition fails and there is no fallback, control proceeds directly there.

A loop body that finishes normally starts the next iteration. Bare `leave` and `continue` target the nearest enclosing loop. To target an outer loop, add a name to its header, as in `for each sample in the batch as sample loop,`, and write `leave the sample loop` or `continue the sample loop` within it. The same forms work with `while`.

The optional name suffix is the final phrase ` as <identifier> loop` before the header comma. The identifier matches `[a-z][a-z0-9-]*`. A name must be unique among currently enclosing loops and can be reused in a disjoint block. A named transfer must match an enclosing loop exactly. Both transfer forms require an enclosing loop.

## Structured intermediate representation (source AST)

The editor’s AST view serializes the parsed document as JSON. Each object has a `type` field. Every instruction and branch header carries its one-based source `line`. A body is an ordered array of statements.

| Type | Fields in addition to `type` |
| --- | --- |
| `Document` | `type_root` (the explicit `TypeRoot` or `null`), `imports`, `records`, `functions`, `descriptions`, `given`, `body` |
| `TypeRoot` | `line` (the `id` line) |
| `Import` | `name`, `line` |
| `Record` | `name`, `fields`, `line` |
| `Function` | `name`, `parameters`, `returns`, `line` |
| `Field` | `name`, `annotation`, `line` |
| `Given` | `text`, `line` |
| `Description` | `name`, `text`, `line` (the header line) |
| `Action` | `text` (the label for a linked step), `line`, `target` (relative path or `null`) |
| `If` | `condition`, `line`, `body`, `or_branches` (ordered `Or` nodes), `otherwise` (an `Otherwise` node or `null`) |
| `Or` | `condition`, `line`, `body` |
| `Otherwise` | `line`, `body` |
| `While` | `condition`, `line`, `body`, `name` |
| `ForEach` | `item` (the whole item description), `line`, `body`, `name` |
| `Leave`, `Continue` | `line`, `target_line` (the resolved loop header), `name` |
| `Return` | `line`, `result` |

An omitted name or result is `null`. A name includes the word `loop`, as in `sample loop`. A loop’s condition or item description excludes its name suffix. The AST preserves unreachable source statements. For example, line 6 of the opening procedure is represented by this node:

```json
{"type": "Continue", "line": 6, "target_line": 4, "name": null}
```

Syntax errors report a message and a one-based line and column. During an invalid edit, the editor retains the last successfully parsed AST and diagram.

## Lowering to a control-flow graph

The parser produces the structured AST. It resolves each `Leave` and `Continue` to its enclosing loop and records the target header in `target_line`. The next pass lowers that AST to a directed graph. The diagram renders this graph.

The only branching primitive in the graph is a decision with two destinations, Yes and No. An `or if` is another decision reached through the preceding No edge. An `otherwise` supplies the final No destination. An action has one successor, and a return has none.

The editor’s **Graph** view shows the compiler output consumed by the diagram. `entry` identifies the first node, and each edge’s `id` identifies its destination in `nodes`. A decision’s `test` is either a `condition` with the source text or a `nextItem` with the item description. Each `nextItem` decision takes the next item of its own loop on Yes. The top-level node types are `Decision`, `Action`, and `Return`.

A definitions-only file has `entry: null` and an empty `nodes` array. A linked action carries its relative `target` into the graph.

| Structured construct | Lowered flow |
| --- | --- |
| `While` | Test the condition. Yes enters the body. No goes to the continuation after the loop. |
| `ForEach` | Check for another item. Yes takes that item and enters the body. No goes to the continuation after the loop. |
| Normal completion of a loop body or a `Continue` targeting that loop | Point back to the loop decision. |
| `Leave` | Point to the same continuation as the target loop’s No edge. |

The table uses source lines to identify the graph nodes for the opening procedure.

| Line | Graph node | Yes | No | Next |
| --- | --- | --- | --- | --- |
| 4 | Decision · another sample in the batch? | 5 | 11 | |
| 5 | Decision · if the sample is incomplete | 4 | 7 | |
| 7 | Decision · or if the sample is contaminated | 11 | 10 | |
| 10 | Action · compare the sample with the baseline | | | 4 |
| 11 | Action · record the findings | | | implicit return |
| — | Implicit return | | | |

Line 5’s Yes edge implements the `continue` on line 6. Line 7’s Yes edge implements the `leave` on line 8. Both repetition and shared destinations require edges that can refer to existing nodes.

## Diagram

The diagram lists imported modules, declared records, function signatures, givens and prose descriptions as context. Expand a record to see its fields, a function to see its parameters and returns, or a multiline description to read its text. The reachable control-flow nodes are actions, decisions, and returns. Each action refers to its source occurrence. Two paths that resume at the same instruction point to one node. Two separately written actions with identical wording remain distinct.

The editor draws an `if` chain as a vertical sequence of pastel yellow diamonds. A matching branch body usually appears to the right. When a nested `leave` needs the left-hand exit line, the editor can place the body below its guard and route the guard’s No path around it on the right. A branch that returns ends at its own rounded terminal.

Lowering retains the source span of each conditional arm and loop, along with the instruction reached on normal completion. The renderer measures these blocks from the inside out. A nested block reserves its side tracks before an enclosing block routes a jump around it. Paths to the same continuation can share a track. When separate paths must cross, a small break in one line distinguishes the crossing from a join.

A `while` lowers to an `if <condition>` decision. A `for each` lowers to an `another <item description>?` decision. A path that repeats points back to that decision. If every path through the body leaves or returns, the diagram needs no arrow back. A `leave` joins the loop’s exit line on the left.

Any path that falls off the end of the document reaches one shared implicit `return` terminal. Lowering adds this terminal to the graph when reachable. Every explicit return is a terminal with its own source line and no outgoing edge.

## Reference procedure

```text
given a research question and a baseline
given an initial comparison
given an experiment budget and a repair budget

while a comparison exists and experiments remain,
    ask the model to write the code for the comparison
    check the code changes
    run the experiment
    record the result

    while the experiment failed and repairs remain,
        ask the model to repair the code using the latest error
        check the code changes
        run the experiment
        record the result

    if the experiment still failed,
        leave

    ask the model to compare the measurements with the baseline
    ask the model if another comparison can answer the research question

    record the findings

    if the model does not propose another comparison,
        leave

    use the proposed comparison as the next comparison
```

Both bare exits target the comparison loop. The repair loop has already ended at each exit.
