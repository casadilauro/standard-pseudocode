const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const oniguruma = require("vscode-oniguruma");
const { Registry, INITIAL } = require("vscode-textmate");
const { highlightNames } = require("../highlighting");

const read = file => readFileSync(path.join(__dirname, file), "utf8");
const study = read("study.irl").split("\n");
const types = read("types.irl").split("\n");

function names(lines) {
  const tokens = [];
  highlightNames(lines, (line, start, length, role, declaration) => {
    tokens.push([lines[line].slice(start, start + length), role, declaration]);
  });
  return tokens;
}

test("declaration roles follow the enclosing definition, in either key order", () => {
  assert.deepEqual(names(types), [
    ["Sample", "type", true], ["title", "property", true], ["parameters", "property", true]
  ]);
  assert.deepEqual(names(study).filter(token => token[2]), [
    ["collect_sample", "function", true], ["sample", "parameter", true], ["batch", "variable", true]
  ]);
});

test("only dotted mentions rooted at an input or output receive member highlighting", () => {
  const lines = [...study,
    "🔬 record sample.owner.name and batch.count.",
    "visit https://sample.title, check /sample.title or sample.irl, then read unrelated.title",
    "[sample.title](steps/sample.title.irl)"
  ];
  assert.deepEqual(names(lines).filter(token => !token[2]).map(token => token.slice(0, 2)), [
    ["sample", "parameter"], ["title", "property"],
    ["sample", "parameter"], ["title", "property"],
    ["sample", "parameter"], ["owner", "property"], ["name", "property"],
    ["batch", "variable"], ["count", "property"]
  ]);
});

test("the VS Code grammar distinguishes imports, type annotations, links and literal descriptions", async () => {
  const wasm = readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm"));
  await oniguruma.loadWASM(wasm);
  const manifest = JSON.parse(read("../package.json"));
  assert.deepEqual(manifest.contributes.languages[0].extensions, [".irl"]);
  const [contribution] = manifest.contributes.grammars;
  const registry = new Registry({
    onigLib: Promise.resolve(oniguruma),
    loadGrammar: async () => JSON.parse(read("../" + contribution.path))
  });
  const grammar = await registry.loadGrammar(contribution.scopeName);
  function scopes(lines) {
    let state = INITIAL;
    return lines.map(line => {
      const { tokens, ruleStack } = grammar.tokenizeLine(line, state);
      state = ruleStack;
      return tokens.map(token => [line.slice(token.startIndex, token.endIndex), token.scopes.at(-1)]);
    });
  }
  const result = scopes(study);
  function role(text, word) {
    const row = result[study.indexOf(text)];
    return row.find(([value]) => value === word)?.[1];
  }
  assert.equal(role("import types", "types"), "entity.name.namespace.irl");
  const annotation = "        batch: array[types.Sample] | null";
  for (const [word, scope] of [
    ["array", "support.type.primitive.irl"], ["types", "entity.name.namespace.irl"],
    [".", "punctuation.accessor.irl"], ["Sample", "entity.name.type.irl"], ["|", "keyword.operator.type.irl"]
  ]) assert.equal(role(annotation, word), scope);
  assert.equal(role("    [collect a sample](steps/collect.irl)", "steps/collect.irl"), "markup.underline.link.irl");
  assert.equal(role("if sample.title is missing,", "if"), "keyword.control.irl");
  assert.equal(role("return the sample.title", "return"), "keyword.control.irl");
  assert.equal(role("    if the text says sample.title, quote it literally", "if"), undefined);
  assert.equal(role("return sample.title verbatim", "return"), undefined);
  assert.ok(scopes(types)[5].some(([name, scope]) => name === "parameters" && scope === "variable.other.property.irl"));
  assert.ok(scopes(["an example is,", "", "if example text", "return the result"])[3]
    .some(([word, scope]) => word === "return" && scope === "keyword.control.irl"));
  registry.dispose();
});
