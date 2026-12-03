import { lowerControlFlow } from "./compiler.mjs?v=2";
import { drawTree, pageHref, readTrail, routineLinks, targetHref } from "./procedure-tree.mjs";
import { createFileExplorer } from "./file-tree.mjs";
import { drawFlowchart, siblingHref } from "./flowchart.mjs";
import { createSourceEditor, setSourceLanguage } from "./spe-editor.js";

const container = document.querySelector("#source");
const initialSource = container.textContent;
const source = createSourceEditor(container);
const statusText = document.querySelector("#status");
const flow = document.querySelector("#flow");
const routineChoice = document.querySelector("#routine-choice");
const routineSelect = routineChoice.querySelector("select");
const tree = document.querySelector("#routine-tree");
const files = document.querySelector("#file-tree");
const selectFile = createFileExplorer(files);
const pages = new Map();
const expanded = new Set();
let trail = readTrail(location.search);
let current;
let generation = 0;
const sourcePath = () => trail.at(-1);

const pane = document.querySelector("#pane");
function showPane(name) {
  pane.value = name;
  document.querySelector("main").dataset.pane = name;
}
pane.addEventListener("change", () => showPane(pane.value));

const preview = document.querySelector(".preview");
const diagram = document.querySelector("#diagram");
const zoomIn = document.querySelector("#zoom-in");
const zoomOut = document.querySelector("#zoom-out");
let zoomPercent = 100;

function setZoom(percent) {
  zoomPercent = Math.min(200, Math.max(25, percent));
  preview.style.setProperty("--preview-scale", zoomPercent / 100);
  document.querySelector("#zoom-level").value = Math.round(zoomPercent) + "%";
  zoomOut.disabled = zoomPercent === 25;
  zoomIn.disabled = zoomPercent === 200;
}

zoomIn.addEventListener("click", () => setZoom(zoomPercent + 25));
zoomOut.addEventListener("click", () => setZoom(zoomPercent - 25));
diagram.addEventListener("wheel", event => {
  if (!(event.ctrlKey || event.metaKey) || !event.deltaY) return;
  event.preventDefault();
  const chart = flow.querySelector("svg");
  const before = chart?.getBoundingClientRect();
  const unit = [1, 16, diagram.clientHeight][event.deltaMode];
  setZoom(zoomPercent * Math.exp(-event.deltaY * unit / 300));
  if (before?.width) {
    const after = chart.getBoundingClientRect();
    const ratio = after.width / before.width;
    diagram.scrollBy(
      after.left - before.left + (event.clientX - before.left) * (ratio - 1),
      after.top - before.top + (event.clientY - before.top) * (ratio - 1),
    );
  }
}, {passive: false});

document.querySelector("#views").addEventListener("change", event => {
  for (const id of ["diagram", "ast", "graph", "grammar"]) {
    document.getElementById(id).hidden = id !== event.target.value;
  }
});

async function loadGrammar(language, request) {
  const grammar = document.querySelector("#grammar");
  try {
    const response = await fetch(language + ".ebnf");
    if (!response.ok) throw new Error();
    const text = await response.text();
    if (request === generation) grammar.textContent = text;
  } catch {
    if (request === generation) grammar.textContent = "Could not load the grammar. Reload the page to try again.";
  }
}

function disclosure(label, ...contents) {
  const item = document.createElement("li");
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = label;
  details.append(summary, ...contents);
  item.append(details);
  return item;
}

function fieldList(fields) {
  const list = document.createElement("dl");
  for (const field of fields) {
    const name = document.createElement("dt");
    const annotation = document.createElement("dd");
    name.textContent = field.name;
    annotation.textContent = field.annotation;
    list.append(name, annotation);
  }
  return list;
}

async function parseSource(path, value) {
  const url = path ? "/parse?" + new URLSearchParams({file: path}) : "/parse";
  const response = await fetch(url, {method: "POST", body: value});
  if (!response.ok && response.status !== 422) {
    throw new Error(response.status === 413 ? "Source exceeds 1 MiB." : "Parser unavailable.");
  }
  const doc = await response.json();
  if (!response.ok) throw new Error(`Line ${doc.line}, column ${doc.column} · ${doc.message}`);
  return doc;
}

async function readPage(path) {
  const page = {source: "", links: new Map()};
  try {
    if (path) {
      const response = await fetch("/source?" + new URLSearchParams({file: path}));
      if (response.status === 404) {
        page.missing = true;
        return page;
      }
      if (!response.ok) throw new Error(response.status === 413 ? "Source exceeds 1 MiB." : "Could not open this source file.");
      page.source = await response.text();
    } else {
      page.source = initialSource;
    }
    page.doc = await parseSource(path, page.source);
    if (!path.endsWith(".irl")) page.links = routineLinks(page.doc.body, path);
  } catch (error) {
    page.error = error.message;
  }
  return page;
}

function loadPage(path) {
  if (!pages.has(path)) pages.set(path, readPage(path));
  return pages.get(path);
}

function showTree() {
  if (!tree.hidden) drawTree(tree, trail, expanded, loadPage);
}

function render(result) {
  const routines = result.functions.filter(fn => fn.body);
  routineSelect.replaceChildren(...routines.map(fn => new Option(fn.kind + " " + fn.name, fn.name)));
  if (result.body.length) routineSelect.add(new Option("Top-level statements", ""), 0);
  routineChoice.hidden = routineSelect.length < 2;
  let selected = routines.find(fn => fn.name === current.routine);
  if (!selected && !(current.routine === "" && result.body.length)) {
    selected = routines.find(fn => fn.kind === "procedure" && fn.name === "main")
      ?? routines.find(fn => fn.kind === "procedure");
    if (!selected && !result.body.length) selected = routines[0];
  }
  current.routine = selected?.name ?? "";
  routineSelect.value = current.routine;
  const graph = lowerControlFlow(selected?.body ?? result.body);
  const targets = new Map();
  const calls = new Map();
  for (const ref of result.routine_refs ?? []) {
    if (ref.caller !== (selected?.name ?? null)) continue;
    const target = (ref.module ? ref.module + ".irl" : "") + "#" + ref.name;
    targets.set(ref.line, target);
    calls.set(target, (ref.module ? ref.module + "." : "") + ref.name);
  }
  for (const node of graph.nodes) {
    if (targets.has(node.id)) node.target = targets.get(node.id);
  }
  flow.replaceChildren(graph.nodes.length ? drawFlowchart(graph.nodes, sourcePath(),
    target => targetHref(trail, target)) : "No procedure steps defined.");
  document.querySelector("#ast").textContent = JSON.stringify(result, null, 2);
  document.querySelector("#graph").textContent = JSON.stringify(graph, null, 2);
  const givens = document.createDocumentFragment();
  if (calls.size) {
    const list = document.createElement("ul");
    for (const [target, name] of calls) {
      const link = document.createElement("a");
      link.href = targetHref(trail, target);
      link.textContent = name;
      link.className = "routine-link";
      const item = document.createElement("li");
      item.append(link);
      list.append(item);
    }
    givens.append(disclosure("Referenced routines", list));
  }
  for (const note of result.todos ?? []) {
    if (note.routine && note.routine !== selected?.name) continue;
    const item = document.createElement("li");
    item.className = "todo";
    item.textContent = `Line ${note.line} · ${note.text}`;
    givens.append(item);
  }
  for (const {name} of result.imports) {
    const item = document.createElement("li");
    const link = document.createElement("a");
    const irl = sourcePath().endsWith(".irl");
    link.textContent = name + (irl ? ".irl" : ".spe");
    link.href = siblingHref(sourcePath(), link.textContent);
    link.target = "_blank";
    link.rel = "noopener";
    item.append(irl ? "Imported module " : "Imported types from ", link);
    givens.append(item);
  }
  for (const fn of result.functions) {
    const signature = document.createDocumentFragment();
    for (const [label, fields] of [["Parameters", fn.parameters], ["Returns", fn.returns]]) {
      if (!fields.length) continue;
      const heading = document.createElement("h4");
      heading.textContent = label;
      signature.append(heading, fieldList(fields));
    }
    givens.append(disclosure(fn.name + "(…)", signature));
  }
  if (result.type_root) givens.append(disclosure("type", "is: null\narguments: object"));
  for (const record of result.records) {
    givens.append(disclosure(record.name, fieldList(record.fields)));
  }
  const context = [...result.given, ...result.descriptions].sort((a, b) => a.line - b.line);
  for (const entry of context) {
    if (entry.type === "Description" && entry.text.includes("\n")) {
      const prose = document.createElement("p");
      prose.textContent = entry.text;
      givens.append(disclosure(entry.name, prose));
      continue;
    }
    const item = document.createElement("li");
    item.textContent = entry.type === "Description" ? `${entry.name} — ${entry.text}` : entry.text;
    givens.append(item);
  }
  document.querySelector("#context h3").textContent =
    result.records.length && !graph.nodes.length && !selected ? "Definitions" : "Procedure context";
  document.querySelector("#context").hidden = !givens.childElementCount;
  document.querySelector("#givens").replaceChildren(givens);
  flow.hidden = false;
  statusText.className = "valid";
  const count = graph.nodes.filter(node => node.type === "Action").length;
  statusText.textContent = graph.nodes.length || selected ? `Valid procedure · ${count} action${count === 1 ? "" : "s"}` : "Valid definitions";
}

function revealRoutine() {
  const fn = current.doc?.functions.find(fn => fn.name === current.routine);
  if (fn) {
    source.setPosition({lineNumber: fn.line, column: 1});
    source.revealLineNearTop(fn.line);
  }
}

routineSelect.addEventListener("change", () => {
  current.routine = routineSelect.value;
  history.replaceState(null, "", pageHref(trail, current.routine));
  render(current.doc);
  revealRoutine();
  showStatus(current);
});

function showStatus(page) {
  if (page.error) {
    statusText.className = "error";
    statusText.textContent = page.error + (page.doc ? " Showing the last valid preview." : "");
  } else if (page.missing) {
    statusText.className = "";
    statusText.textContent = "This routine has no definition yet. You can draft it here.";
  }
}

async function update(page, version, path) {
  try {
    const doc = await parseSource(path, page.source);
    if (version !== page.revision) return;
    page.doc = doc;
    page.parsedRevision = version;
    if (!path.endsWith(".irl")) page.links = routineLinks(doc.body, path);
    page.error = "";
    if (current === page) render(doc);
    showTree();
  } catch (error) {
    if (version !== page.revision) return;
    page.error = error.message;
    if (current === page) showStatus(page);
  }
}

source.onDidChangeModelContent(event => {
  if (event.isFlush) return; // Loading a page with setValue is not a user edit.
  const page = current;
  page.source = source.getValue();
  page.missing = false;
  page.revision = (page.revision ?? 0) + 1;
  clearTimeout(page.timer);
  const version = page.revision;
  const path = sourcePath();
  page.timer = setTimeout(() => update(page, version, path), 150);
});

async function openSource() {
  const request = ++generation;
  trail = readTrail(location.search);
  const path = sourcePath();
  current = null;
  routineChoice.hidden = true;
  const language = path.endsWith(".irl") ? "irl" : "spe";
  tree.hidden = language === "irl";
  files.hidden = language !== "irl";
  const sidebarTitle = language === "irl" ? "Files" : "Procedures";
  document.querySelector("#procedure-heading").textContent = sidebarTitle;
  pane.querySelector('option[value="procedures"]').textContent = sidebarTitle;
  if (language === "irl") {
    selectFile(path);
  } else {
    for (let depth = 1; depth <= trail.length; depth++) expanded.add(pageHref(trail.slice(0, depth)));
  }
  setSourceLanguage(source, language);
  document.querySelector(".language").textContent = language === "irl" ? "Intermediate Representation Language" : "Structured Procedural English";
  document.querySelector("#irl-hint").hidden = language !== "irl";
  document.querySelector("#spe-hint").hidden = language !== "spe";
  document.querySelector("#grammar").textContent = "Loading grammar…";
  loadGrammar(language, request);
  source.updateOptions({readOnly: true});
  source.setValue("");
  document.querySelector(".extension").textContent = path || ".spe";
  document.querySelector("#context").hidden = true;
  flow.hidden = true;
  flow.replaceChildren();
  for (const id of ["ast", "graph"]) document.getElementById(id).textContent = "Waiting for a valid procedure.";
  statusText.className = "";
  statusText.textContent = "Reading source…";
  const page = await loadPage(path);
  if (request !== generation) return;
  current = page;
  const requestedRoutine = new URLSearchParams(location.search).get("routine");
  if (language === "irl") current.routine = requestedRoutine ?? undefined;
  source.setValue(page.source);
  source.updateOptions({readOnly: false});
  if (page.doc) render(page.doc);
  if (requestedRoutine) revealRoutine();
  showStatus(page);
  showTree();
}

document.addEventListener("click", event => {
  const link = event.target.closest("#routine-tree a, #file-tree a, #flow a.routine-link, #givens a.routine-link");
  if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (tree.contains(link) || files.contains(link)) showPane("editor");
  history.pushState(null, "", link.getAttribute("href"));
  openSource();
});
window.addEventListener("popstate", openSource);

function highlightAction(event) {
  const step = event.target.closest("[data-action-line]");
  if (!step || !current?.doc || current.error || current.parsedRevision !== current.revision) return;
  if (event.type === "keydown" && !["Enter", " "].includes(event.key)) return;
  event.preventDefault();
  const line = Number(step.dataset.actionLine);
  const model = source.getModel();
  showPane("editor");
  source.focus();
  source.setSelection({
    startLineNumber: line, startColumn: model.getLineFirstNonWhitespaceColumn(line),
    endLineNumber: line, endColumn: model.getLineLastNonWhitespaceColumn(line),
  });
  source.revealLineInCenterIfOutsideViewport(line);
  statusText.textContent = `Selected action on line ${line}.`;
  if (sourcePath().endsWith(".irl")) return;
  if (sourcePath() && current.revision === undefined) {
    const command = document.createElement("code");
    const filename = sourcePath().replaceAll("'", "'\\''");
    command.textContent = `python3 -m spe_routines -- '${filename}' ${line}`;
    statusText.append(" Define this action in the saved file with ", command);
  } else {
    statusText.append(" Save this draft to a .spe file to define the routine on disk.");
  }
}
flow.addEventListener("click", highlightAction);
flow.addEventListener("keydown", highlightAction);
openSource();
// Studio can also serve a project directory without the bundled example.
const examples = document.querySelector(".examples");
const overview = new URL(examples.querySelector("a").href);
fetch("/source" + overview.search).then(response => { examples.hidden = !response.ok; }).catch(() => {});
