import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import test from "node:test";
import {lowerControlFlow} from "../viewer/compiler.mjs";
import {layoutFlowchart} from "../viewer/flowchart.mjs";

test("IRL loops, cases and returns lower to reachable edges and renderable nodes", () => {
  const input = `function helper(a)
  return a + 1
procedure main(values):
  for i in values:
    do:
      i = helper(i)
    while i < 3
    switch i:
      case 3:
        return i
      case 4:
        accept(i)
      default:
        while i > 0:
          i = i - 1
  return 0`;
  const ast = JSON.parse(execFileSync("python3", ["-Bc", `import irl, json, sys
print(json.dumps(irl.parse(sys.stdin.read()), default=lambda n: {"type":type(n).__name__, **vars(n)}))`],
    {cwd: new URL("../", import.meta.url), input, encoding: "utf8"}));
  const graph = lowerControlFlow(ast.functions[1].body);
  assert.equal(graph.entry, 4);
  assert.deepEqual(graph.nodes.map(n => [n.id, n.edges.map(e => e.id)]), [
    [4, [6, 16]], [6, [7]], [7, [6, 8]], [8, [10, 11]], [10, []],
    [11, [12, 14]], [12, [4]], [14, [15, 4]], [15, [14]], [16, []],
  ]);
  assert.equal(graph.nodes[3].test.selector, "i");
  const {boxes} = layoutFlowchart(graph.nodes, {measureText: text => ({width: text.length * 8})});
  assert.equal(boxes.size, graph.nodes.length);
  assert.deepEqual(lowerControlFlow(ast.functions[0].body).nodes.map(n => n.id), [2]);
});
