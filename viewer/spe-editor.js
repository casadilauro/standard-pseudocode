import { editor, languages } from "./vendor/monaco/editor.api.js";

globalThis.MonacoEnvironment = {
  getWorker: () => new Worker(new URL("./vendor/monaco/editor.worker.js", import.meta.url), {type: "module"}),
};

languages.register({id: "spe", extensions: [".spe"]});
languages.setMonarchTokensProvider("spe", {
  defaultToken: "",
  tokenizer: {
    root: [
      [/^---\s*$/, "delimiter", "@definition"],
      [/^(an? )(.+)( is,\s*)$/, ["keyword", "type", {token: "keyword", next: "@description"}]],
      [/^(\s*)(\[)([^\[\]]+)(\]\()([^()]+\.spe)(\)\s*)$/, ["", "delimiter", "link", "delimiter", "path", "delimiter"]],
      [/^(\s*)(given|import|or if|if|otherwise|while|for each|leave|continue|return)(?=\s|[,:]|$)/, ["", "keyword"]],
      [/.+/, ""],
    ],
    definition: [
      [/^---\s*$/, "delimiter", "@pop"],
      [/\b(?:id|is|arguments|parameters|returns|type|function)(?=:)/, "keyword"],
      [/[A-Za-z_]\w*(?=:)/, "field"],
      [/[A-Za-z_]\w*/, "type"],
      [/[:.|{}\[\]]/, "delimiter"],
    ],
    description: [
      [/^\s*$/, ""],
      [/^ {4}.*/, "", "@multilineDescription"],
      [/.+/, "", "@pop"],
    ],
    multilineDescription: [
      [/^ {4}.*|^\s*$/, ""],
      [/./, "@rematch", "@popall"],
    ],
  },
});

languages.register({id: "irl", extensions: [".irl"]});
languages.setMonarchTokensProvider("irl", {
  tokenizer: {
    root: [
      [/^\s*\/\/.*/, "comment"],
      [/ {2,}\/\/.*|\s\/\/(?=[ \t]+[A-Za-z_]).*/, "comment"],
      [/!!.*/, "todo"],
      [/\/\*/, "comment", "@comment"],
      [/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/, "string"],
      [/\b(?:import|struct|function|procedure|const|return|if|then|else|switch|case|default|for|in|while|do|and|or|not|is|true|false|null|mock)\b/, "keyword"],
      [/\b(?:string|int|float|number|bool|array)\b/, "type"],
      [/\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/, "number"],
      [/[A-Za-z_]\w*/, ""],
    ],
    comment: [[/\*\//, "comment", "@pop"], [/[^*]+|\*/, "comment"]],
  },
});

export function setSourceLanguage(source, language) {
  editor.setModelLanguage(source.getModel(), language);
}

editor.defineTheme("spe-studio", {
  base: "vs",
  inherit: true,
  rules: [
    {token: "keyword", foreground: "753C86", fontStyle: "bold"},
    {token: "type", foreground: "206657"},
    {token: "todo.irl", foreground: "AD2535", fontStyle: "bold"},
    {token: "field", foreground: "805220"},
    {token: "link", foreground: "265E78"},
    {token: "path", foreground: "884119"},
    {token: "delimiter", foreground: "56665B"},
  ],
  colors: {"editor.foreground": "#213C30"},
});

export function createSourceEditor(container) {
  container.replaceChildren();
  return editor.create(container, {
    language: "spe",
    theme: "spe-studio",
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
    tabSize: 4,
    insertSpaces: true,
  });
}
