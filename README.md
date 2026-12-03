# IRL Studio

Write and diagram procedures in Intermediate Representation Language (IRL).

Run `npm ci` from this directory to install and build the local Monaco source
editor. Then run `python3 main.py` and open
[IRL Studio](http://127.0.0.1:8000). Studio requires Node.js and npm for setup,
Python 3.10 or newer to serve it, and a browser.
Edit the source on the left. Select **Diagram** for the process, **AST** for the
parser's JSON tree with node types and source lines, **Graph** for the lowered
nodes and their destinations, or **Grammar** for the current EBNF. The preview
shows the last successful parse. Edits live in the current
page and are lost on reload.

Scroll inside the file tree, source editor, or preview. Use **−** and **+**
to zoom the preview from 25% to 200%. Over the diagram, you can also pinch on a
trackpad or hold Ctrl or Command while scrolling. On narrow screens, use the
pane selector in the header to switch between Files, Source, and Preview.

## Intermediate Representation Language

Open **Examples → Sum measurements** to edit the bundled IRL example.
For your own file, open `/?file=path/to/program.irl`. The routine selector previews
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

Open **Examples → AI Scientist v2**. Studio starts at `procedure main` in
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

See the [example reading guide](examples/README.md) for the phase modules and study settings.

## Python parser

Use `irl.parse(source, base_dir=directory)` for an unsaved buffer. The default
directory is the current working directory. Use `irl.parse_file(path)` to load
a saved file and resolve its sibling imports.

Run parser checks with `python3 -m unittest discover -s tests` and flowchart
checks with `node --test tests/*.test.mjs`.
