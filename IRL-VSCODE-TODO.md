# IRL for VS Code

Open a folder, edit a `.irl` file, and run **IRL: Open Diagram to the Side**. The source is an ordinary text file. Explorer owns files and folders, Problems shows parse errors, Outline lists definitions, and the diagram is a read-only preview. The extension requires no project manifest or running web server.

## 1. Open and edit IRL files

- [x] Register the language ID `irl` with `.irl` as its sole file association.
- [x] Share Studio's lexical rules for keywords, built-in types, strings, numbers, comments, and `!!` notes. Use two spaces by default, as in the repository examples.
- [x] Highlight modules, struct and routine declarations, calls, parameters, and field access in VS Code. Use the theme's error color and bold text for unfinished `!!` notes.
- [x] Use Explorer for creating, opening, renaming, and moving files and folders.

**Check** — Open the repository's `examples` folder. Open `total.irl` for a short procedure and `ai-scientist-v2.irl` for a workflow with imports. Both use the native text editor.

### What gets highlighted

| IRL source | What the editor identifies |
|---|---|
| `import types` and the annotation `types.Sample` | `types` is the module name in both places. `Sample` is a type reference. |
| `function positive(number value) -> number:` | `positive` declares a routine and `value` is its parameter. `procedure main(...)` uses the same routine-name styling. |
| `array[number] values` in `struct Batch:` | `Batch` declares a type, `values` declares a field, and `array` and `number` are built-in types. |
| `batch.values` and `ideas.generate_idea(...)` | `values` is a property. When `ideas` is imported, it is a module and `generate_idea` is a routine call. |
| `5 // 2 // quotient` | The numbers and trailing comment get distinct scopes. The first pair of slashes performs floor division. |
| `!! Read the measurements` | Bold red marks unfinished work. Quoted and commented-out `!!` markers keep their string or comment styling. |

Python's Pylance classifies modules, functions, parameters, and properties separately. TypeScript classifies a getter's name as a property, which matches how a reader sees it in `sample.title`. Rust tooling also distinguishes modules, structs, and fields. IRL borrows those distinctions for the roles its source can express. [Pylance token types](https://github.com/microsoft/pylance-release#semantic-highlighting) · [TypeScript classifier](https://github.com/microsoft/TypeScript/blob/v5.9.3/src/services/classifier2020.ts#L288-L306) · [rust-analyzer highlight tags](https://github.com/rust-lang/rust-analyzer/blob/master/crates/ide/src/syntax_highlighting/tags.rs)

To try the highlighter from this repository, run `code --extensionDevelopmentPath="$PWD/vscode-irl" "$PWD/examples/total.irl"`. Use **Developer: Inspect Editor Tokens and Scopes** on `Batch`, `positive`, or `values` to see which role and theme rule apply. [VS Code semantic highlighting](https://code.visualstudio.com/api/language-extensions/semantic-highlight-guide)

To install the highlighter in your regular VS Code profile, run these commands from the repository root. After installation, opening any `.irl` file activates it automatically.

```sh
cd vscode-irl
npx --yes --package=@vscode/vsce@3 vsce package --allow-missing-repository --skip-license --no-dependencies
code --install-extension ./irl-language-0.1.1.vsix
```

## 2. Parse the editor buffer and publish diagnostics

- [ ] Reuse the Python parser behind a small stdin/stdout adapter packaged with the extension. Send the document's text and directory. Return the typed AST on success or a diagnostic with a file, line, column, and message on failure. Use the same parse result for all editor features.
- [ ] Use the IRL parser's sibling-module resolution for `import types` and surface missing imports in the editor.
- [ ] Parse on open and after a short edit debounce, including when the preview is closed. Read open imports from their editor buffers and other imports from disk. Refresh affected documents when an imported file changes.
- [ ] Report errors in Problems and underline the source location. Convert parser positions to VS Code ranges. Clear corrected diagnostics and discard results superseded by newer edits.

**Check** — Remove the colon from `if value > 0:` in `total.irl` and verify that Problems points to that line before saving. Restore the colon and verify that the error clears. Rename an imported struct in an unsaved `types.irl` buffer and verify that a reference to its old name is flagged in `study.irl`.

## 3. Preview and navigate the diagram

- [ ] Add **IRL: Open Diagram to the Side** to the Command Palette and IRL editor title bar. Open one webview beside the source. Reuse it as the user switches IRL files. Focusing the preview itself keeps the current diagram visible.
- [ ] Pass the AST body through `lowerControlFlow` in `viewer/compiler.mjs`, then pass the resulting nodes to `drawFlowchart` in `viewer/flowchart.mjs`. Package the renderer, routing, and diagram styles with the extension. Preserve zoom and keyboard activation.
- [ ] Update from unsaved edits. On a parse error, identify the displayed diagram as the last valid one for that file. A file with no successful parse gets an empty preview with its error. A valid definitions-only file gets a “No procedure steps” message.
- [ ] Selecting an action reveals its source line. Selecting a routine call opens the routine's definition in the source pane and updates the same preview.

**Check** — Open the preview for `ai-scientist-v2.irl`. Follow the call to `ideas.generate_idea` into `ideas.irl`. Use VS Code's Back command to return to `main` and its diagram.

## 4. Expose inspection through native editors

- [ ] Make routine calls and imports navigable from source. Use the same resolution as the parser and preview.
- [ ] Populate Outline from AST source locations. Selecting a record or function reveals its declaration. Use hovers for field types and function signatures.
- [ ] Provide **IRL: Show AST** and **IRL: Show Graph JSON** as read-only JSON documents. **IRL: Show Grammar** opens the bundled IRL grammar as text.

**Check** — With the preview closed, follow `import types`, select a record in Outline, then inspect the AST for its name and source line. Open the graph JSON for `study.irl` and compare its branch destinations with the diagram.

## 5. Verify the installable extension

- [ ] Cover relative links, sibling imports, dirty buffers, diagnostic positions, and out-of-order parse results with focused tests. Reuse the existing control-flow and layout tests for the shared renderer.
- [ ] Build and install the VSIX in a clean VS Code profile with Python 3.10+ available. Open a separate folder containing only the IRL examples above and a sibling type definition. Run the editing, preview, navigation, and inspection checks using the installed package.

**Done when** — The packaged extension completes that workflow from an ordinary folder. Every procedure, imported module, linked target, and language fixture used by the extension has the `.irl` suffix.
