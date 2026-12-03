# IRL for VS Code

Open a folder, edit a `.irl` file, and run **IRL: Open Diagram to the Side**. The source is an ordinary text file. Explorer owns files and folders, Problems shows parse errors, Outline lists definitions, and the diagram is a read-only preview. The extension requires no project manifest or running web server.

## 1. Open and edit IRL files

- [x] Register the language ID `irl` with `.irl` as its sole file association.
- [x] Add a TextMate grammar for control flow, imports, definitions, and whole-line procedure links. Keep description bodies as literal prose. Configure four-space indentation for IRL.
- [x] Distinguish declaration names, parameters, named outputs, and dotted field references with VS Code semantic tokens. Let the active theme choose colors.
- [ ] Use Explorer for creating, opening, renaming, and moving files and folders. A procedure's location on disk determines how its relative links resolve.

**Check** — Open a folder containing `study.irl` and `steps/collect.irl`. Both open in the native text editor with IRL highlighting. Edit, save, and reopen either file from Explorer.

### What gets highlighted

| IRL source | What the editor identifies |
|---|---|
| `import types` and the annotation `types.Sample` | `types` is the module name in both places. `Sample` is a type reference. |
| `id: collect_sample` | A function declaration when the same block says `is: function`. A block with `is: type` declares a type. The keys can appear in either order. |
| `title: string` in a record | `title` declares a property. `string` is a built-in type. |
| `sample: types.Sample` under `parameters` | `sample` declares a parameter. Under `returns`, a name declares an output variable. |
| `return the sample.title` | If the file declares `sample` as an input or output, the editor highlights the root in that role and `title` as a property. This is a reading aid for dotted mentions in procedure text. Field existence is unchecked. |
| `[collect a sample](steps/collect.irl)` | The label and relative file path each get a link scope. A label can be any phrase. |

Python's Pylance classifies modules, functions, parameters, and properties separately. TypeScript classifies a getter's name as a property, which matches how a reader sees it in `sample.title`. Rust tooling also distinguishes modules, structs, and fields. IRL borrows those distinctions for the roles its source can express. [Pylance token types](https://github.com/microsoft/pylance-release#semantic-highlighting) · [TypeScript classifier](https://github.com/microsoft/TypeScript/blob/v5.9.3/src/services/classifier2020.ts#L288-L306) · [rust-analyzer highlight tags](https://github.com/rust-lang/rust-analyzer/blob/master/crates/ide/src/syntax_highlighting/tags.rs)

To try the highlighter from this repository, run `code --extensionDevelopmentPath="$PWD/vscode-irl" "$PWD/vscode-irl/test/study.irl"`. Use **Developer: Inspect Editor Tokens and Scopes** on `types`, `collect_sample`, or `title` to see which role and theme rule apply. [VS Code semantic highlighting](https://code.visualstudio.com/api/language-extensions/semantic-highlight-guide)

To install the highlighter in your regular VS Code profile, run these commands from the repository root. After installation, opening any `.irl` file activates it automatically.

```sh
cd vscode-irl
npx --yes --package=@vscode/vsce@3 vsce package --allow-missing-repository --skip-license --no-dependencies
code --install-extension ./irl-language-0.1.0.vsix
```

## 2. Parse the editor buffer and publish diagnostics

- [ ] Reuse the Python parser behind a small stdin/stdout adapter packaged with the extension. Send the document's text and directory. Return the typed AST on success or a diagnostic with a file, line, column, and message on failure. Use the same parse result for all editor features.
- [ ] Make `import types` resolve to the sibling `types.irl`. Validate procedure links as relative `.irl` paths. Apply that suffix in the parser, filesystem checks, grammar, and error messages. An import must resolve. A procedure link may point to a file the author plans to create.
- [ ] Parse on open and after a short edit debounce, including when the preview is closed. Read open imports from their editor buffers and other imports from disk. Refresh affected documents when an imported file changes.
- [ ] Report errors in Problems and underline the source location. Convert parser positions to VS Code ranges. Clear corrected diagnostics and discard results superseded by newer edits.

**Check** — Remove the comma from an `if` header and verify that Problems points to that line before saving. Restore the comma and verify that the error clears. Rename an imported record in an unsaved `types.irl` buffer and verify that a reference to its old name is flagged in `study.irl`.

## 3. Preview and navigate the diagram

- [ ] Add **IRL: Open Diagram to the Side** to the Command Palette and IRL editor title bar. Open one webview beside the source. Reuse it as the user switches IRL files. Focusing the preview itself keeps the current diagram visible.
- [ ] Pass the AST body through `lowerControlFlow` in `viewer/compiler.mjs`, then pass the resulting nodes to `drawFlowchart` in `viewer/flowchart.mjs`. Package the renderer, routing, and diagram styles with the extension. Preserve zoom and keyboard activation.
- [ ] Update from unsaved edits. On a parse error, identify the displayed diagram as the last valid one for that file. A file with no successful parse gets an empty preview with its error. A valid definitions-only file gets a “No procedure steps” message.
- [ ] Selecting a plain action reveals its source line. Selecting a linked action opens the target in the source pane and updates the same preview. Resolve the target against the containing file. If it is missing, show the expected path so the author can create it in Explorer.

**Check** — Put the following in `study.irl` and put `record the measurement` in `steps/collect.irl`. Open the preview and select the linked action. The child opens beside its single-step diagram. Select that step to reveal line 1. Use VS Code's Back command to return to the parent and its loop.

```irl
while samples remain,
    [collect a sample](steps/collect.irl)
return the measurements
```

## 4. Expose inspection through native editors

- [ ] Make procedure links and imports navigable from source. Use the same path resolution as the parser and preview.
- [ ] Populate Outline from AST source locations. Selecting a record or function reveals its declaration. Use hovers for field types and function signatures.
- [ ] Provide **IRL: Show AST** and **IRL: Show Graph JSON** as read-only JSON documents. **IRL: Show Grammar** opens the bundled IRL grammar as text.

**Check** — With the preview closed, follow `import types`, select a record in Outline, then inspect the AST for its name and source line. Open the graph JSON for `study.irl` and compare its branch destinations with the diagram.

## 5. Verify the installable extension

- [ ] Cover relative links, sibling imports, dirty buffers, diagnostic positions, and out-of-order parse results with focused tests. Reuse the existing control-flow and layout tests for the shared renderer.
- [ ] Build and install the VSIX in a clean VS Code profile with Python 3.10+ available. Open a separate folder containing only the IRL examples above and a sibling type definition. Run the editing, preview, navigation, and inspection checks using the installed package.

**Done when** — The packaged extension completes that workflow from an ordinary folder. Every procedure, imported module, linked target, and language fixture used by the extension has the `.irl` suffix.
