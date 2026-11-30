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

Run `python3 main.py` from this directory and open
[SPE Studio](http://127.0.0.1:8000). Requires Python 3.10 or newer and a browser.
Edit the source on the left. Select **Diagram** for the process, **AST** for the
parser's JSON tree with node types and source lines, **Graph** for the lowered
nodes and their destinations, or **Grammar** for the current EBNF. The preview
shows the last successful parse. Edits live in the current
page and are lost on reload.

Declare record types before the procedure and annotate any inputs that use them.
Fields and inputs appear in the AST. The diagram lists the inputs above the steps.

```text
a report is,
    a title (string),
    a confidence score (number)

given a draft (report)
given a baseline

compare the draft with the baseline
return the draft
```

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
from spe import parse

document = parse("given a baseline\nrun the experiment")
assert document.given[0].text == "a baseline"
assert document.body[0].line == 2
```

Run parser checks with `python3 -m unittest discover -s tests` and flowchart
checks with `node --test tests/flowchart.test.mjs`. Future work is tracked in the
[implementation roadmap](ROADMAP.md).
