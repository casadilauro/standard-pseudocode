import { lowerControlFlow } from "./compiler.mjs?v=2";
import { drawFlowchart } from "./flowchart.mjs";

const source = document.querySelector("#source");
const statusText = document.querySelector("#status");
const flow = document.querySelector("#flow");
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
    const response = await fetch("/parse", {method: "POST", body: source.value});
    if (!response.ok && response.status !== 422) {
      throw new Error(response.status === 413 ? "Source exceeds 1 MiB." : "Parser unavailable.");
    }
    const result = await response.json();
    if (version !== revision) return;
    if (response.status === 422) {
      throw new Error(`Line ${result.line}, column ${result.column} · ${result.message}`);
    }
    const graph = lowerControlFlow(result.body);
    flow.replaceChildren(drawFlowchart(graph.nodes));
    document.querySelector("#ast").textContent = JSON.stringify(result, null, 2);
    document.querySelector("#graph").textContent = JSON.stringify(graph, null, 2);
    const givens = document.createDocumentFragment();
    for (const {text, annotation} of result.given) {
      const item = document.createElement("li");
      item.textContent = annotation ? `${text} (${annotation})` : text;
      givens.append(item);
    }
    document.querySelector("#givens").replaceChildren(givens);
    document.querySelector("#context").hidden = !result.given.length;
    flow.hidden = false;
    statusText.className = "valid";
    const count = graph.nodes.filter(node => node.type === "Action").length;
    statusText.textContent = `Valid procedure · ${count} action${count === 1 ? "" : "s"}`;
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
update(revision);
loadGrammar();
