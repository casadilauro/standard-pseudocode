import { editor, languages } from "./vendor/monaco/editor.api.js";
import irl from "./vendor/monaco/irl-lexer.js";

globalThis.MonacoEnvironment = {
  getWorker: () => new Worker(new URL("./vendor/monaco/editor.worker.js", import.meta.url), {type: "module"}),
};

languages.register({id: "irl", extensions: [".irl"]});
languages.setMonarchTokensProvider("irl", irl.monarch);

editor.defineTheme("irl-studio", {
  base: "vs",
  inherit: true,
  rules: [
    {token: "keyword", foreground: "753C86", fontStyle: "bold"},
    {token: "type", foreground: "206657"},
    {token: "todo.irl", foreground: "AD2535", fontStyle: "bold"},
    {token: "delimiter", foreground: "56665B"},
  ],
  colors: {"editor.foreground": "#213C30"},
});

export function createSourceEditor(container) {
  container.replaceChildren();
  return editor.create(container, {
    language: "irl",
    theme: "irl-studio",
    ariaLabel: "Procedure source",
    automaticLayout: true,
    fontFamily: getComputedStyle(container).getPropertyValue("--mono"),
    fontSize: 15,
    lineHeight: 26,
    padding: {top: 20, bottom: 20},
    minimap: {enabled: false},
    wordWrap: "on",
    scrollBeyondLastLine: false,
    detectIndentation: false,
    tabSize: 2,
    insertSpaces: true,
  });
}
