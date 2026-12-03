const vscode = require("vscode");
const { highlightDocument } = require("./highlighting");

function activate(context) {
  const roles = ["namespace", "function", "method", "type", "property", "parameter", "variable"];
  const legend = new vscode.SemanticTokensLegend(roles, ["declaration"]);
  const cache = new WeakMap();
  function tokens(document) {
    let entry = cache.get(document);
    if (entry?.version !== document.version) {
      entry = { version: document.version, ...highlightDocument(document.getText().split(/\r\n|\r|\n/)) };
      cache.set(document, entry);
    }
    return entry;
  }
  const provider = vscode.languages.registerDocumentSemanticTokensProvider("irl", {
    provideDocumentSemanticTokens(document) {
      const builder = new vscode.SemanticTokensBuilder(legend);
      for (const { line, start, length, role, declaration } of tokens(document).names) {
        builder.push(line, start, length, roles.indexOf(role), declaration ? 1 : 0);
      }
      return builder.build();
    }
  }, legend);

  const todoStyle = vscode.window.createTextEditorDecorationType({
    color: new vscode.ThemeColor("editorError.foreground"), fontWeight: "bold"
  });
  function decorate(editor) {
    if (editor.document.languageId !== "irl") return;
    editor.setDecorations(todoStyle, tokens(editor.document).notes.map(({ line, start, length }) =>
      new vscode.Range(line, start, line, start + length)));
  }
  const { window, workspace } = vscode;
  window.visibleTextEditors.forEach(decorate);
  context.subscriptions.push(provider, todoStyle,
    window.onDidChangeVisibleTextEditors(editors => editors.forEach(decorate)),
    workspace.onDidChangeTextDocument(({ document }) => {
      for (const editor of window.visibleTextEditors) if (editor.document === document) decorate(editor);
    })
  );
}

module.exports = { activate };
