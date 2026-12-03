const vscode = require("vscode");
const { highlightNames } = require("./highlighting");

function activate(context) {
  const roles = ["function", "type", "property", "parameter", "variable"];
  const legend = new vscode.SemanticTokensLegend(roles, ["declaration"]);
  const provider = vscode.languages.registerDocumentSemanticTokensProvider("irl", {
    provideDocumentSemanticTokens(document) {
      const builder = new vscode.SemanticTokensBuilder(legend);
      highlightNames(document.getText().split(/\r\n|\r|\n/), (line, start, length, role, declaration) => {
        builder.push(line, start, length, roles.indexOf(role), declaration ? 1 : 0);
      });
      return builder.build();
    }
  }, legend);
  context.subscriptions.push(provider);
}

module.exports = { activate };
