const { lexDocument } = require("./lexer");

function highlightDocument(lines) {
  const { code, notes } = lexDocument(lines);
  const names = [];
  const modules = new Set();
  const types = new Set();
  for (const [head, name] of code) {
    if (head?.word === "import" && name?.identifier) modules.add(name.word);
    if (head?.word === "struct" && name?.identifier) types.add(name.word);
  }

  const parameters = new Set();
  let insideStruct = false;
  for (const [line, tokens] of code.entries()) {
    if (!tokens.length) continue;
    const head = tokens[0].word;
    if (/^\S/.test(lines[line])) {
      parameters.clear();
      insideStruct = head === "struct";
    }
    const signature = head === "function" || head === "procedure";
    const endParams = signature ? tokens.findIndex(t => t.word === ")") : -1;
    const assign = tokens.findIndex(t => t.word === "=");
    // In a typed local declaration the name before '=' follows its annotation.
    const typedLocal = assign > 1 && tokens[assign - 1].identifier && tokens[assign - 2].word !== ".";
    let mockType = false;
    for (const [i, token] of tokens.entries()) {
      if (token.word === "mock") mockType = true;
      if (token.word === ")") mockType = false;
      if (!token.identifier) continue;
      const { word, start } = token;
      const previous = tokens[i - 1]?.word;
      const next = tokens[i + 1]?.word;
      let role;
      let declaration = false;
      if (i === 1 && (head === "import" || head === "struct" || signature)) {
        role = head === "import" ? "namespace" : head === "struct" ? "type" : "function";
        declaration = true;
      } else if (signature && i < endParams && (next === "," || next === ")")) {
        parameters.add(word);
        role = "parameter";
        declaration = true;
      } else if (insideStruct && head !== "struct" && i === tokens.length - 1) {
        role = "property";
        declaration = true;
      } else if (modules.has(word) && previous !== ".") {
        role = "namespace";
      } else if (signature || insideStruct || mockType || (typedLocal && i < assign - 1)) {
        role = "type";
      } else if (typedLocal && i === assign - 1) {
        role = "variable";
        declaration = true;
      } else if (previous === ".") {
        role = next === "(" ? (modules.has(tokens[i - 2]?.word) ? "function" : "method") : "property";
      } else if (parameters.has(word)) {
        role = "parameter";
      } else if (types.has(word)) {
        role = "type";
      } else if (next === "(") {
        role = "function";
      }
      if (role) names.push({ line, start, length: word.length, role, declaration });
    }
  }
  return { names, notes };
}

module.exports = { highlightDocument };
