# SPE Studio

Write a procedure in Structured Procedural English and see its steps in order.
End each block header with a comma and indent its steps by four spaces.
The [SPE v0 specification](SPEC.md) defines the language, source AST, and diagram.

```text
given a baseline

while comparisons remain,
    run the next comparison
    if the comparison failed,
        leave
    otherwise,
        compare the result with the baseline
record the findings
```

Run `npm ci` from this directory to install and build the local Monaco source
editor. Then run `python3 main.py` and open
[SPE Studio](http://127.0.0.1:8000). Studio requires Node.js and npm for setup,
Python 3.10 or newer to serve it, and a browser.
Edit the source on the left. Select **Diagram** for the process, **AST** for the
parser's JSON tree with node types and source lines, **Graph** for the lowered
nodes and their destinations, or **Grammar** for the current EBNF. The preview
shows the last successful parse. Edits live in the current
page and are lost on reload.

Scroll inside the procedure tree, source editor, or preview. Use **−** and **+**
to zoom the preview from 25% to 200%. Over the diagram, you can also pinch on a
trackpad or hold Ctrl or Command while scrolling. On narrow screens, use the
pane selector in the header to switch between Procedures, Source, and Preview.

Start a procedure with plain steps. When a step deserves its own file, wrap it
in a Markdown link. The target can be written later.

```text
[initialize the preliminary investigation tree with an empty root](02-01-initialize-study-tree.typed.spe)
for each stage,
    [search the stage tree](02-02-search-stage-tree.spe)
return the experiment log
```

Start with `given` for context and `a … is,` or `an … is,` for a description.
Use one line of arbitrary text, or indent several lines by four spaces.

```text
given a research proposal
a research proposal is,
a working title and some experiments we might run

initialize the study tree
```

As details settle, write their YAML frontmatter in the procedure or share
it across procedures. For example, put these records in a sibling `types.spe`.

```text
---
id: ResearchProposal
is: type
arguments:
    title: string
    experiments: array[string]
---

---
id: ExperimentTree
is: type
arguments:
    proposal: ResearchProposal
---
```

In the procedure, write `import types` and qualify each shared record with
`types.`. The choice of the first experiment can stay in prose.

```text
import types

---
id: initialize_study_tree
is: function
arguments:
    parameters:
        proposal: types.ResearchProposal
        run_seed: number
    returns:
        tree: types.ExperimentTree
---

given a research proposal
a first experiment is,
    Something small enough to run this week.
    The team will choose the comparison after reviewing the proposal.

initialize the study tree
```

With Studio running from this repository, choose **Examples → AI Scientist v2 overview**.
Follow a topic through idea generation, stage search, replication, writing and review.
The same menu opens the workshop evaluation and shared type library. Select a linked
step to see its procedure, or expand a signature, record or multiline prompt to
read it alongside the diagram. [Open the example in Studio](http://127.0.0.1:8000/?file=examples/ai-scientist-v2.spe) · [Reading guide](examples/README.md)

## Intermediate Representation Language

Open **Examples → IRL · Sum measurements** to edit the bundled IRL example.
For your own file, open `/?file=path/to/program.irl`. Studio selects the
grammar and editor language from the extension. The routine selector previews
an individual function, procedure, or the file’s top-level statements. A
procedure named `main` opens first. Select **Grammar** for the [IRL syntax](viewer/irl.ebnf).

```text
function sum(number a, number b) -> number:
  return a + b

procedure main(a, b):
  int result = sum(a, b)
  return result
```

Indent blocks with spaces. Functions can omit parameter and return types.
Struct fields, typed variables and constants accept primitives, struct names and
`array[type]`. Switch cases take the first match. A `do:` suite runs before its
trailing `while condition` test.

Mark unfinished logic with `!!` on its own line or after a statement. Everything
after the marker on that line is prose. Studio shows the note in red in the
editor and beside the selected routine’s diagram. An indented note can be the
entire body while you sketch a function or branch.

```text
function load_measurements() -> array[number]:
  !! Read the latest measurements from the instrument.
  values = mock(array[number])
  return values
```

`mock(type)` stands in for a value of any IRL type, including a named struct or
a nested array. Use it in an assignment, a call, or directly in `return`.

### One entry point across files

Open **Examples → IRL · AI Scientist v2**. Studio starts at `procedure main` in
`ai-scientist-v2.irl`. Select a call in the diagram to open the callee’s file
and routine. **Referenced routines** includes nested calls and callbacks.
The **Files** sidebar shows IRL files in their project folders. Expand a folder
to browse its files, including modules the current file does not import.
Browser Back returns to the caller. [Open the IRL workflow](http://127.0.0.1:8000/?file=examples/ai-scientist-v2.irl)

Put `import study` at the top of an IRL file to load declarations from
`study.irl` in the same directory. Call `study.conduct_study(...)` when the
flow reaches that step. An import makes routines and structs available under
their module name. Import order has no effect on the workflow. Within a module,
call local functions by name. Imported files contain declarations only, with
`procedure main` reserved for the entry file. Imports must be acyclic.

Use qualified types in signatures and mocks, such as `types.RunSettings` or
`mock(types.Manuscript)`. A union such as `types.ResearchProposal | null`
describes the two possible results. Studio resolves imports from saved sibling
files and checks their exported names. The Python entry point for the same
check is `irl.parse_file("examples/ai-scientist-v2.irl")`.

Use `/* ... */` for block comments and `//` for a comment line. Within a line,
two spaces before `//` introduce a comment. A spaced word after a spaced
`//` also starts a comment, as in `5 // 2 // quotient`. To divide by a named
value, write `total//count` or `total // (count)`.

## Grow a procedure tree

Start with a saved file such as `study.spe` containing two steps:

```text
prepare the experiment
record the findings
```

List its undefined actions with their source line numbers, then define the first
one. The command prints the path of the new procedure.

```sh
python3 -m spe_routines study.spe
python3 -m spe_routines study.spe 1 --body "check the instruments"
python3 -m spe_routines study/1-prepare-the-experiment.spe 1 --body "read the calibration date"
```

Each command converts just the selected action into a relative link. The
parent keeps its other steps. Omit `--body` to seed the child with the
selected action text. If the action already links to a missing file, the
command creates it at that location. Existing child files are protected.

Start Studio and open `/?file=study.spe`. In **Procedures**, click a name to
read its source and diagram, or use its disclosure arrow to show or hide its
children. Click a plain action in the diagram to highlight its source line.
Linked actions open their child in the same tree. Browser edits stay in this
tab while you navigate. The command works on saved files, so save any drafts
in your text editor before reloading Studio to see changes on disk.

Use `or if <condition>,` to test another condition if the earlier ones failed.
Only the first matching branch runs. An optional final `otherwise,` handles the
remaining cases.

```text
while the measurements are unstable,
    if the sample is missing,
        collect a sample
    or if the sample is stale,
        replace the sample
    otherwise,
        measure the sample
record the findings
```

To update older procedures, replace each block header’s final colon with a
comma. Change `or <condition>,` to `or if <condition>,` and bare `or,` to `otherwise,`.

Use `leave` to exit the nearest loop. A named exit can also leave an outer
loop. In the diagram, `while` appears as an `if <condition>` decision.
Yes enters the body and No exits.
An arrow back to the decision means another iteration is possible. If every
path leaves or returns, the diagram checks the condition just once. A
`leave` and the condition's exit arrow share the same next step.
The AST records the target loop's header in `target_line`.

Use `for each` to visit one item at a time. The diagram asks whether another
item is available. An empty collection goes directly to the following step.

```text
for each sample in the batch,
    if the sample is incomplete,
        continue
    compare the sample with the baseline
record the findings
```

Use `continue` to skip the rest of the current iteration and check the
condition again. Like `leave`, it targets the nearest enclosing loop by default.

```text
while samples remain,
    read the next sample
    if the sample is incomplete,
        continue
    record the measurement
```

Use `return` to finish the procedure, optionally naming the result. For example:

```text
while samples remain,
    read the next sample
    if the sample meets the criteria,
        return the matching sample
return the search summary
```

To use the parser directly:

```python
from spe import parse, parse_file

document = parse("given a baseline\nrun the experiment")
assert document.given[0].text == "a baseline"
assert document.body[0].line == 2

study = parse_file("examples/02-run-study.spe")
assert study.imports[0].name == "types"
```

`parse_file` resolves imports beside the file. For unsaved text, pass the
containing directory with `parse(source, base_dir=directory)`. Its default is
the current working directory.

Export a record as JSON Schema, including the types it references. The output
can be used with a JSON Schema validator or a Pydantic model generator.

```sh
python3 -m spe_schema examples/types.spe ExperimentTree
```

Run parser checks with `python3 -m unittest discover -s tests` and flowchart
checks with `node --test tests/*.test.mjs`. Future work is tracked in the
[implementation roadmap](ROADMAP.md).
