const assert = require("node:assert/strict");
const { readFileSync, readdirSync } = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const oniguruma = require("vscode-oniguruma");
const { Registry, INITIAL } = require("vscode-textmate");
const { highlightDocument } = require("../highlighting");
const grammar = require("../irl.tmLanguage.json");

const examples = path.join(__dirname, "../../examples");
function readExample(file) { return readFileSync(path.join(examples, file), "utf8").split("\n"); }
function nameTokens(lines) {
  return highlightDocument(lines).names.map(({ line, start, length, role, declaration }) =>
    [lines[line].slice(start, start + length), role, declaration]);
}

test("all shipped IRL examples highlight every struct, function, procedure and import declaration", () => {
  const files = readdirSync(examples).filter(file => file.endsWith(".irl"));
  assert.ok(files.includes("ai-scientist-v2.irl"));
  for (const file of files) {
    const lines = readExample(file);
    const tokens = nameTokens(lines);
    for (const line of lines) {
      const match = /^(struct|function|procedure|import) (\w+)/.exec(line);
      if (!match) continue;
      const role = { struct: "type", function: "function", procedure: "function", import: "namespace" }[match[1]];
      assert.ok(tokens.some(([word, type, decl]) => word === match[2] && type === role && decl), line);
    }
  }
});

test("qualified types, scoped parameters, fields, calls and array indexing use native name roles", () => {
  const lines = [
    "import lab", "struct Batch:", "  array[lab.Sample] values",
    "procedure main(Batch batch, index) -> lab.Sample:",
    "  return lab.collect(batch.values[index].title)",
    "function other():", "  return mock(lab.Sample) !! ignore lab.call()"
  ];
  assert.deepEqual(nameTokens(lines), [
    ["lab", "namespace", true], ["Batch", "type", true], ["lab", "namespace", false],
    ["Sample", "type", false], ["values", "property", true], ["main", "function", true],
    ["Batch", "type", false], ["batch", "parameter", true], ["index", "parameter", true],
    ["lab", "namespace", false], ["Sample", "type", false], ["lab", "namespace", false],
    ["collect", "function", false], ["batch", "parameter", false], ["values", "property", false],
    ["index", "parameter", false], ["title", "property", false], ["other", "function", true],
    ["lab", "namespace", false], ["Sample", "type", false]
  ]);
  assert.deepEqual(nameTokens(["function f(value):", "  if value == 0:", "    return value",
    "function g():", "  return value"]).filter(([word]) => word === "value"), [
    ["value", "parameter", true], ["value", "parameter", false], ["value", "parameter", false]
  ]);
});

test("TODO emphasis and name ranges skip line comments, block comments and quoted literals", () => {
  const lines = [
    'print("🔬 !! literal /*") !! actual note',
    "/* !! hidden", "function pretend() */ real()  // !! hidden", "// !! hidden again",
    "number n = 5 // 2 // quotient", "  !! implement later"
  ];
  const { notes } = highlightDocument(lines);
  assert.deepEqual(notes.map(({ line, start, length }) => lines[line].slice(start, start + length)),
    ["!! actual note", "!! implement later"]);
  assert.deepEqual(nameTokens(lines).map(([name]) => name), ["print", "real", "n"]);
});

test("TextMate uses Studio's lexical categories including floor division and multi-line comments", async () => {
  await oniguruma.loadWASM(readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm")));
  const registry = new Registry({ onigLib: Promise.resolve(oniguruma), loadGrammar: async () => grammar });
  const tokenizer = await registry.loadGrammar("source.irl");
  const lines = [
    'return mock(array[int]) !! read inputs', 'int n = 5 // 2 // quotient',
    'total//count', 'total // (count)  // 2 operands', '"https://host/ // word /* literal */"',
    "/* !! hidden", "still a comment */ return -1.5e+2", "  // read measurements",
    "procedure f():", "  if true and not false then", "    return null"
  ];
  let state = INITIAL;
  const actual = lines.map(line => {
    const result = tokenizer.tokenizeLine(line, state);
    state = result.ruleStack;
    return result.tokens.flatMap(t => {
      const scope = t.scopes.at(-1);
      return ["source.irl", "meta.identifier.irl"].includes(scope) ? [] :
        [[line.slice(t.startIndex, t.endIndex).trim(), scope.split(".")[0]]];
    });
  });
  assert.deepEqual(actual, [
    [["return", "keyword"], ["mock", "keyword"], ["array", "support"], ["int", "support"], ["!! read inputs", "markup"]],
    [["int", "support"], ["5", "constant"], ["2", "constant"], ["// quotient", "comment"]],
    [], [["// 2 operands", "comment"]], [['"https://host/ // word /* literal */"', "string"]],
    [["/*", "comment"], ["!! hidden", "comment"]],
    [["still a comment", "comment"], ["*/", "comment"], ["return", "keyword"], ["1.5e+2", "constant"]],
    [["// read measurements", "comment"]], [["procedure", "keyword"]],
    [["if", "keyword"], ["true", "keyword"], ["and", "keyword"], ["not", "keyword"], ["false", "keyword"], ["then", "keyword"]],
    [["return", "keyword"], ["null", "keyword"]]
  ]);
  registry.dispose();
});
