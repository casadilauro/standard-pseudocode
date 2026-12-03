import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import test from "node:test";
import tm from "vscode-textmate";
import onig from "vscode-oniguruma";
import { createRequire } from "node:module";
import { compile } from "../../node_modules/monaco-editor/esm/vs/editor/standalone/common/monarch/monarchCompile.js";
import { MonarchTokenizer } from "../../node_modules/monaco-editor/esm/vs/editor/standalone/common/monarch/monarchLexer.js";
import lexer from "../lexer.js";

const require = createRequire(import.meta.url);
const examples = new URL("../../examples/", import.meta.url);

test("Monaco and VS Code assign the same lexical category to every character in the IRL examples", async () => {
  await onig.loadWASM(readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm")));
  const registry = new tm.Registry({ onigLib: Promise.resolve(onig), loadGrammar: async () => require("../irl.tmLanguage.json") });
  const native = await registry.loadGrammar("source.irl");
  const studio = new MonarchTokenizer(null, null, "irl", compile("irl", lexer.monarch), {
    getValue: () => Infinity, onDidChangeConfiguration: () => ({ dispose() {} })
  });
  const kinds = { comment: "comment", keyword: "keyword", string: "string", constant: "number", support: "type", markup: "todo" };
  for (const file of readdirSync(examples).filter(file => file.endsWith(".irl"))) {
    let monacoState = studio.getInitialState(), nativeState = tm.INITIAL;
    const lines = readFileSync(new URL(file, examples), "utf8").split(/\r?\n/);
    for (const [i, line] of lines.entries()) {
      const m = studio.tokenize(line, true, monacoState);
      const v = native.tokenizeLine(line, nativeState);
      monacoState = m.endState;
      nativeState = v.ruleStack;
      const expected = Array(line.length).fill("");
      const actual = expected.slice();
      for (const [j, t] of m.tokens.entries()) {
        const kind = t.type.split(".")[0];
        if (kind && kind !== "source") expected.fill(kind, t.offset, m.tokens[j + 1]?.offset ?? line.length);
      }
      for (const t of v.tokens) {
        const kind = kinds[t.scopes.at(-1).split(".")[0]];
        if (kind) actual.fill(kind, t.startIndex, t.endIndex);
      }
      assert.deepEqual(actual, expected, file + " line " + (i + 1));
    }
  }
  studio.dispose();
  registry.dispose();
});
