const { patterns } = require("./irl.tmLanguage.json");

const studioTokens = {
  "comment.line.double-slash.irl": "comment",
  "markup.bold.todo.irl": "todo",
  "comment.block.irl": "comment",
  "string.quoted.irl": "string",
  "keyword.control.irl": "keyword",
  "support.type.primitive.irl": "type",
  "constant.numeric.irl": "number",
  "meta.identifier.irl": ""
};
const block = patterns.find(rule => rule.begin);
const blockEnd = new RegExp(block.end, "g");
const root = patterns.map(rule => {
  const token = studioTokens[rule.name];
  if (token === undefined) throw new Error("Missing Studio token for " + rule.name);
  return rule.begin ? [new RegExp(rule.begin), token, "@comment"] : [new RegExp(rule.match), token];
});

const monarch = {
  tokenizer: {
    root,
    comment: [[new RegExp(block.end), "comment", "@pop"], [/[^*]+|\*/, "comment"]]
  }
};

// Keep punctuation for name classification. Comments and strings consume their contents first.
const scan = new RegExp(root.map(([re]) => "(" + re.source + ")").join("|") + "|->|==|!=|<=|>=|//|\\S", "g");

function lexDocument(lines) {
  let inComment = false;
  const notes = [];
  const code = lines.map((text, line) => {
    const tokens = [];
    scan.lastIndex = 0;
    while (scan.lastIndex < text.length) {
      if (inComment) {
        blockEnd.lastIndex = scan.lastIndex;
        if (!blockEnd.exec(text)) break;
        scan.lastIndex = blockEnd.lastIndex;
        inComment = false;
      }
      const match = scan.exec(text);
      if (!match) break;
      const rule = root[match.slice(1).findIndex(group => group !== undefined)];
      const word = match[0];
      if (rule?.[2] === "@comment") inComment = true;
      else if (rule?.[1] === "todo") notes.push({ line, start: match.index, length: word.length });
      else if (rule?.[1] !== "comment") tokens.push({ word, start: match.index, identifier: rule?.[1] === "" });
    }
    return tokens;
  });
  return { code, notes };
}

module.exports = { monarch, lexDocument };
