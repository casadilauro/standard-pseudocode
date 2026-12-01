import { lowerControlFlow } from "./compiler.mjs?v=2";
import { drawFlowchart, siblingHref } from "./flowchart.mjs";

const source = document.querySelector("#source");
const statusText = document.querySelector("#status");
const flow = document.querySelector("#flow");
const sourcePath = new URLSearchParams(location.search).get("file") ?? "";
let revision = 0;
let timer;

document.querySelector("#views").addEventListener("change", event => {
  for (const id of ["diagram", "ast", "graph", "grammar"]) {
    document.getElementById(id).hidden = id !== event.target.value;
  }
});

async function loadGrammar() {
  const grammar = document.querySelector("#grammar");
  try {
    const response = await fetch("spe.ebnf");
    if (!response.ok) throw new Error();
    grammar.textContent = await response.text();
  } catch {
    grammar.textContent = "Could not load the grammar. Reload the page to try again.";
  }
}

async function update(version) {
  try {
    const url = sourcePath ? "/parse?" + new URLSearchParams({file: sourcePath}) : "/parse";
    const response = await fetch(url, {method: "POST", body: source.value});
    if (!response.ok && response.status !== 422) {
      throw new Error(response.status === 413 ? "Source exceeds 1 MiB." : "Parser unavailable.");
    }
    const result = await response.json();
    if (version !== revision) return;
    if (response.status === 422) {
      throw new Error(`Line ${result.line}, column ${result.column} · ${result.message}`);
    }
    const graph = lowerControlFlow(result.body);
    flow.replaceChildren(graph.nodes.length ? drawFlowchart(graph.nodes, sourcePath) : "No procedure steps defined.");
    document.querySelector("#ast").textContent = JSON.stringify(result, null, 2);
    document.querySelector("#graph").textContent = JSON.stringify(graph, null, 2);
    const givens = document.createDocumentFragment();
    for (const {name} of result.imports) {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.textContent = name + ".spe";
      link.href = siblingHref(sourcePath, link.textContent);
      link.target = "_blank";
      link.rel = "noopener";
      item.append("Imported types from ", link);
      givens.append(item);
    }
    const fields = entries => entries.map(f => `${f.name}: ${f.annotation}`).join(", ");
    for (const fn of result.functions) {
      const item = document.createElement("li");
      item.textContent = `${fn.name}(${fields(fn.parameters)})` + (fn.returns.length ? " → " + fields(fn.returns) : "");
      givens.append(item);
    }
    const context = [...result.given, ...result.descriptions].sort((a, b) => a.line - b.line);
    for (const entry of context) {
      const item = document.createElement("li");
      item.textContent = entry.type === "Description" ? `${entry.name} — ${entry.text}` : entry.text;
      givens.append(item);
    }
    document.querySelector("#context").hidden = !givens.childElementCount;
    document.querySelector("#givens").replaceChildren(givens);
    flow.hidden = false;
    statusText.className = "valid";
    const count = graph.nodes.filter(node => node.type === "Action").length;
    statusText.textContent = graph.nodes.length ? `Valid procedure · ${count} action${count === 1 ? "" : "s"}` : "Valid definitions";
  } catch (error) {
    if (version !== revision) return;
    statusText.className = "error";
    statusText.textContent = error.message + (flow.hidden ? "" : " Showing the last valid preview.");
  }
}

source.addEventListener("input", () => {
  revision++;
  clearTimeout(timer);
  timer = setTimeout(() => update(revision), 150);
});
async function openSource() {
  if (sourcePath) {
    document.querySelector(".extension").textContent = sourcePath;
    source.value = "";
    try {
      const response = await fetch("/source?" + new URLSearchParams({file: sourcePath}));
      if (response.status === 404) {
        if (!revision) statusText.textContent = "This file has no definition yet. You can draft it here.";
        return;
      }
      if (!response.ok) throw new Error(response.status === 413 ? "Source exceeds 1 MiB." : "Could not open this SPE file.");
      const contents = await response.text();
      if (revision) return;
      source.value = contents;
    } catch (error) {
      if (!revision) {
        statusText.className = "error";
        statusText.textContent = error.message;
      }
      return;
    }
  }
  update(revision);
}
openSource();
loadGrammar();
