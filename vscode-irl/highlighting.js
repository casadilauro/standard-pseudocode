// A declaration's kind may appear after its id and arguments.
function highlightDeclaration(lines, start, end, bindings, emit) {
  const kindLine = lines.slice(start, end).find(line => /^is: +\S/.test(line));
  const kind = kindLine?.slice(3).trim();
  if (!["function", "type", "null", "None"].includes(kind)) return;

  let section;
  for (let line = start; line < end; line++) {
    const text = lines[line];
    if (!text.trim()) continue;
    const id = /^id: +([A-Za-z_][A-Za-z0-9_]*)\s*$/.exec(text);
    if (id) {
      emit(line, text.indexOf(id[1], 3), id[1].length, kind === "function" ? "function" : "type", true);
    }

    const field = /^( +)([A-Za-z_][A-Za-z0-9_]*):/.exec(text);
    if (!field) {
      section = undefined;
      continue;
    }
    const [, indent, name] = field;
    if (kind === "function" && indent.length === 4) {
      section = name;
    } else if (kind === "type" && indent.length === 4) {
      emit(line, 4, name.length, "property", true);
    } else if (kind === "function" && indent.length === 8 && ["parameters", "returns"].includes(section)) {
      const role = section === "parameters" ? "parameter" : "variable";
      bindings.set(name, role);
      emit(line, 8, name.length, role, true);
    }
  }
}

function highlightNames(lines, emit) {
  const bindings = new Map();
  let line = 0;
  while (line < lines.length) {
    const text = lines[line].trimEnd();
    if (text === "---") {
      const start = ++line;
      while (line < lines.length && lines[line].trimEnd() !== "---") line++;
      highlightDeclaration(lines, start, line, bindings, emit);
    } else if (text && !/^import(?:\s|$)/.test(text)) {
      break;
    }
    line++;
  }

  if (!bindings.size) return;
  for (; line < lines.length; line++) {
    const text = lines[line];
    if (/^an? \S(?:.*\S)? is,\s*$/.test(text)) {
      while (line + 1 < lines.length && !lines[line + 1].trim()) line++;
      if (lines[line + 1]?.startsWith("    ")) {
        while (line + 1 < lines.length && (/^ {4}/.test(lines[line + 1]) || !lines[line + 1].trim())) line++;
      } else {
        line++;
      }
      continue;
    }
    if (/^\s*\[[^\]]*\]\(.*\)\s*$/.test(text)) continue;

    // A dotted mention is an editor convention in prose. Its root must be a named input or output.
    const chain = /(?<![\p{L}\p{N}_./\\:@-])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?![\p{L}\p{N}_/@\\-]|\.\w)/gu;
    for (const match of text.matchAll(chain)) {
      const names = match[0].split(".");
      const role = bindings.get(names[0]);
      if (!role || match[0].endsWith(".irl")) continue;
      let column = match.index;
      for (const [index, name] of names.entries()) {
        emit(line, column, name.length, index === 0 ? role : "property", false);
        column += name.length + 1;
      }
    }
  }
}

module.exports = { highlightNames };
