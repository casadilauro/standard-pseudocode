import assert from "node:assert/strict";
import {execFileSync} from "node:child_process";
import test from "node:test";
import {lowerControlFlow} from "../viewer/compiler.mjs";
import {buildGraph, layoutFlowchart} from "../viewer/flowchart.mjs";

const action = (line, text) => ({type: "Action", line, text});
const leave = (line, target_line) => ({type: "Leave", line, target_line});

test("definition-only files have no entry, and linked actions keep their target and successor", () => {
  assert.deepEqual(lowerControlFlow([]), {entry: null, nodes: []});
  const linked = {...action(3, "search the stage tree"), target: "stages/search.typed.spe"};
  const graph = lowerControlFlow([{type: "ForEach", line: 2, item: "stage", body: [linked]}]);
  assert.deepEqual(graph.nodes[1], {id: 3, type: "Action", text: linked.text, target: linked.target,
    lane: 0, edges: [{id: 2}]});
});

test("a revision branch can leave or repeat beside a fallback containing its own loop", () => {
  const graph = buildGraph([{type: "ForEach", line: 1, item: "revision", body: [
    {type: "If", line: 2, condition: "ICML", body: [
      action(3, "revise manuscript"),
      {type: "If", line: 4, condition: "no change", body: [leave(5, 1)]},
      action(6, "apply revision"),
    ], otherwise: {body: [
      action(8, "measure page use"),
      {type: "ForEach", line: 9, item: "figure", body: [action(10, "review figure")]},
      action(11, "revise selection"),
    ]}},
  ]}, action(12, "compile")]);
  const {boxes, exits} = layoutFlowchart(graph, {measureText: s => ({width: s.length * 8})});
  const [header, venue, check, apply, fallback, figures] = [1, 2, 4, 6, 8, 9].map(id => boxes.get(id));
  assert.equal(venue.bypass.edge.id, 8);
  assert.ok(check.right < venue.bypass.rail && venue.bypass.rail < fallback.left);
  assert.equal(check.mid, apply.mid);
  assert.ok(apply.right < check.left);
  assert.equal(apply.repeatHeader, header);
  assert.ok([...check.exitPorts.values()][0].y > apply.bottom);
  assert.deepEqual([...exits.keys()], [boxes.get(12)]);
  assert.equal(figures.skipLeft, figures.left);
  assert.ok(figures.skipLeft - 32 > check.right);
});

test("a guard around a nested leave bypasses on the right and keeps the loop exit clear on the left", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "attempts remain", body: [
    {type: "If", line: 2, condition: "baseline displaced", body: [
      action(3, "check learning curves"),
      {type: "If", line: 4, condition: "goal satisfied", body: [leave(5, 1)]},
    ]},
    action(6, "check runtime"),
  ]}, action(7, "select implementation")]);
  const {boxes} = layoutFlowchart(graph, {measureText: s => ({width: s.length * 8})});
  const guard = boxes.get(2), check = boxes.get(3), goal = boxes.get(4), runtime = boxes.get(6);
  assert.ok(guard.bottom < check.y && check.bottom < goal.y && goal.bottom < runtime.y);
  assert.equal(guard.x, goal.x);
  assert.equal(goal.x, runtime.x);
  assert.deepEqual(guard.bypass.edge, {id: 6, label: "No"});
  assert.ok(guard.bypass.rail > Math.max(guard.right, check.right, goal.right));
  const leaveEdge = graph.find(n => n.id === 4).edges[0];
  assert.equal(leaveEdge.id, 7);
  assert.deepEqual(goal.exitPorts.get(leaveEdge), {down: false, y: goal.mid});
});

test("nested No paths join below the last action for both loop returns and forward fallthrough", () => {
  const checks = {type: "If", line: 3, condition: "there are matching records", body: [
    action(4, "select references"),
    {type: "If", line: 5, condition: "any references were selected", body: [
      action(6, "insert bibliography entries"), action(7, "integrate citations"), action(8, "apply the citation edit"),
    ]},
  ]};
  for (const repeat of [true, false]) {
    const body = [action(2, "search literature"), checks];
    const graph = buildGraph(repeat ? [{type: "While", line: 1, condition: "queries remain", body}] : body);
    const {boxes} = layoutFlowchart(graph, {measureText: s => ({width: s.length * 8})});
    const [outer, inner, last] = [3, 5, 8].map(id => boxes.get(id));
    const ports = graph.filter(n => [3, 5, 8].includes(n.id)).map(n => boxes.get(n.id).joinPorts.get(n.edges.at(-1)));
    assert.ok(ports.every(p => p.y === ports[0].y && p.y > last.bottom && p.y < boxes.get(0).y));
    assert.deepEqual(ports.map(p => p.nextX), repeat ? [inner.x, last.x, undefined] : [undefined, outer.x, inner.x]);
  }
});

test("the parsed AST retains loop controls and the compiler lowers them to conditional edges", () => {
  const source = `for each sample as sample loop,
    while checking,
        if incomplete,
            continue the sample loop
        or if cancelled,
            leave the sample loop
        otherwise,
            return the sample
record findings`;
  const parseSource = `import json, sys
from spe import parse
doc = parse(sys.stdin.read())
print(json.dumps(doc, default=lambda node: {"type": type(node).__name__, **vars(node)}))`;
  const json = execFileSync("python3", ["-B", "-c", parseSource], {
    cwd: new URL("../", import.meta.url), input: source, encoding: "utf8",
  });
  const ast = JSON.parse(json);
  const graph = lowerControlFlow(ast.body);
  assert.deepEqual(ast, JSON.parse(json));
  const branch = ast.body[0].body[0].body[0];
  assert.equal(branch.body[0].type, "Continue");
  assert.equal(branch.or_branches[0].body[0].type, "Leave");
  assert.equal(graph.entry, 1);
  assert.deepEqual(graph.nodes[0].test, {kind: "nextItem", item: "sample"});
  assert.deepEqual(graph.nodes[1].test, {kind: "condition", text: "checking"});
  assert.deepEqual(graph.nodes.map(n => [n.id, n.type, n.edges.map(e => e.id)]), [
    [1, "Decision", [2, 9]], [2, "Decision", [3, 1]], [3, "Decision", [1, 5]],
    [5, "Decision", [9, 8]], [8, "Return", []], [9, "Action", [0]], [0, "Return", []],
  ]);
});

test("for each checks for another item after the body or continue and shares its exit with leave", () => {
  const graph = buildGraph([{type: "ForEach", line: 1, item: "sample in the batch", body: [
    {type: "If", line: 2, condition: "incomplete", body: [{type: "Continue", line: 3, target_line: 1}],
      or_branches: [{line: 4, condition: "cancelled", body: [leave(5, 1)]}]},
    action(6, "record the sample"),
  ]}, {type: "Return", line: 7, result: "the findings"}]);
  assert.equal(graph[0].type, "Decision");
  assert.equal(graph[0].text, "another sample in the batch?");
  assert.deepEqual(graph.map(({id, edges}) => [id, edges]), [
    [1, [{id: 2, label: "Yes"}, {id: 7, label: "No"}]],
    [2, [{id: 1, continue: 3, label: "Yes"}, {id: 4, label: "No"}]],
    [4, [{id: 7, leave: 5, leaveLoop: 1, label: "Yes"}, {id: 6, label: "No"}]],
    [6, [{id: 1}]], [7, []],
  ]);
});

test("conditions stack vertically with matching bodies beside them and the fallback below", () => {
  const graph = buildGraph([{type: "If", line: 1, condition: "missing",
    body: [action(2, "collect"), action(3, "measure")],
    or_branches: [{line: 4, condition: "stale", body: [{type: "Return", line: 5}]}],
    otherwise: {body: [action(7, "keep")]}}, action(8, "finish")]);
  const {boxes} = layoutFlowchart(graph, {measureText: s => ({width: s.length * 8})});
  const [first, collect, measure, second, stop, fallback, finish] = [...boxes.values()];
  assert.equal(first.x, second.x);
  assert.equal(first.mid, collect.mid);
  assert.equal(second.mid, stop.mid);
  assert.ok(first.right < collect.left && collect.bottom < measure.y && measure.bottom < second.y);
  assert.equal(collect.x, fallback.x);
  assert.ok(second.bottom < fallback.y && fallback.bottom < finish.y);
  assert.equal(finish.x, first.x);
});

test("failure goes directly to findings and a completed comparison repeats the loop", () => {
  const graph = buildGraph([
    action(4, "prepare the experiment"),
    {type: "While", line: 5, condition: "comparisons remain", body: [
      action(6, "run the next comparison"),
      {type: "If", line: 7, condition: "the comparison failed", body: [leave(8, 5)],
        otherwise: {body: [action(10, "compare the result with the baseline")]}},
    ]},
    action(11, "record the findings"),
  ]);
  assert.equal(graph[1].type, "Decision");
  assert.equal(graph[1].text, "if comparisons remain");
  const {boxes, exits} = layoutFlowchart(graph, {measureText: s => ({width: s.length * 8})});
  assert.deepEqual([...exits.keys()], [boxes.get(11)]);
  for (const [node, edge] of [[graph[1], graph[1].edges[1]], [graph[3], graph[3].edges[0]]]) {
    const box = boxes.get(node.id);
    assert.deepEqual(box.exitPorts.get(edge), {down: false, y: box.mid});
  }
  assert.equal(boxes.get(10).exitPorts, undefined);
  assert.deepEqual(graph.map(({id, edges}) => [id, edges]), [
    [4, [{id: 5}]],
    [5, [{id: 6, label: "Yes"}, {id: 11, label: "No"}]],
    [6, [{id: 7}]],
    [7, [{id: 11, leave: 8, leaveLoop: 5, label: "Yes"}, {id: 10, label: "No"}]],
    [10, [{id: 5}]],
    [11, [{id: 0}]],
    [0, []],
  ]);
});

test("a loop whose body always leaves or returns becomes a decision with one shared continuation", () => {
  const graph = buildGraph([
    action(4, "prepare the experiment"),
    {type: "While", line: 5, condition: "comparisons remain", body: [
      action(6, "run the next comparison"),
      {type: "If", line: 7, condition: "the comparison failed", body: [leave(8, 5)],
        otherwise: {body: [{type: "Return", line: 10, result: "compare the result with the baseline"}]}},
    ]},
    action(11, "record the findings"),
  ]);
  assert.deepEqual(graph.map(({id, type, edges}) => [id, type, edges.map(e => [e.label, e.id])]), [
    [4, "Action", [[undefined, 5]]],
    [5, "Decision", [["Yes", 6], ["No", 11]]],
    [6, "Action", [[undefined, 7]]],
    [7, "Decision", [["Yes", 11], ["No", 10]]],
    [10, "Return", []],
    [11, "Action", [[undefined, 0]]],
    [0, "Return", []],
  ]);
});

test("nested exits resolve through enclosing blocks and omit unreachable actions", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active", body: [
    {type: "While", line: 2, condition: "retry", body: [
      {type: "If", line: 3, condition: "failed", body: [leave(4, 1)],
        otherwise: {body: [leave(6, 2)]}},
      action(7, "unreachable"),
    ]},
    action(8, "record attempt"),
  ]}]);
  assert.deepEqual(graph.map(node => node.id), [1, 2, 3, 8, 0]);
  assert.deepEqual(graph[2].edges, [{id: 0, leave: 4, leaveLoop: 1, label: "Yes"}, {id: 8, leave: 6, leaveLoop: 2, label: "No"}]);
  assert.deepEqual(graph[3].edges, [{id: 1}]);
});

test("explicit and implicit returns are terminals on their respective paths", () => {
  const graph = buildGraph([{type: "If", line: 1, condition: "ready",
    body: [{type: "Return", line: 2, result: "the findings"}]}]);
  assert.deepEqual(graph[0].edges, [{id: 2, label: "Yes"}, {id: 0, label: "No"}]);
  assert.deepEqual(graph.slice(1).map(({type, text, edges}) => [type, text, edges]), [
    ["Return", "return the findings", []],
    ["Return", "return", []],
  ]);
});

test("a chain of alternatives inside a loop takes the first match", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "unstable", body: [
    {type: "If", line: 2, condition: "missing", body: [action(3, "collect")], or_branches: [
      {line: 4, condition: "stale", body: [action(5, "replace")]},
      {line: 6, condition: "redundant", body: [leave(7, 1)]},
    ], otherwise: {body: [{type: "Continue", line: 9, target_line: 1}]}},
    action(10, "measure"),
  ]}, action(11, "finish")]);
  assert.equal(graph[0].text, "if unstable");
  assert.deepEqual(graph.filter(node => node.type === "Decision").map(node => node.id), [1, 2, 4, 6]);
  assert.equal(graph.find(node => node.id === 4).text, "or if stale");
  assert.deepEqual(graph.map(({id, edges}) => [id, edges]), [
    [1, [{id: 2, label: "Yes"}, {id: 11, label: "No"}]],
    [2, [{id: 3, label: "Yes"}, {id: 4, label: "No"}]], [3, [{id: 10}]],
    [4, [{id: 5, label: "Yes"}, {id: 6, label: "No"}]], [5, [{id: 10}]],
    [6, [{id: 11, leave: 7, leaveLoop: 1, label: "Yes"}, {id: 1, continue: 9, label: "No"}]],
    [10, [{id: 1}]], [11, [{id: 0}]], [0, []],
  ]);
});

test("continue rechecks the selected header and skips the rest of the iteration", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active", body: [
    {type: "While", line: 2, condition: "retry", body: [
      {type: "If", line: 3, condition: "retryable", body: [{type: "Continue", line: 4, target_line: 2}],
        otherwise: {body: [{type: "Continue", line: 6, target_line: 1}]}},
      action(7, "unreachable"),
    ]},
    action(8, "record completed repairs"),
  ]}]);
  assert.deepEqual(graph.map(node => node.id), [1, 2, 3, 8, 0]);
  assert.deepEqual(graph[2].edges, [
    {id: 2, continue: 4, label: "Yes"},
    {id: 1, continue: 6, label: "No"},
  ]);
  assert.deepEqual(graph[1].edges[1], {id: 8, label: "No"});
});

test("a loop containing only continue returns to itself when true and exits when false", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active",
    body: [{type: "Continue", line: 2, target_line: 1}]}]);
  assert.deepEqual(graph[0].edges, [{id: 1, continue: 2, label: "Yes"}, {id: 0, label: "No"}]);
});

test("return ends its path inside a nested loop while other paths can reach later steps", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active", body: [
    {type: "While", line: 2, condition: "searching", body: [
      {type: "If", line: 3, condition: "found", body: [
        {type: "Return", line: 4, result: "the matching sample"}, action(5, "unreachable"),
      ]},
      action(6, "read another sample"),
    ]},
  ]}, {type: "Return", line: 7, result: null}, action(8, "also unreachable")]);
  assert.deepEqual(graph.map(node => node.id), [1, 2, 3, 4, 6, 7]);
  assert.deepEqual(graph[0].edges[1], {id: 7, label: "No"});
  assert.deepEqual(graph[2].edges, [{id: 4, label: "Yes"}, {id: 6, label: "No"}]);
  assert.deepEqual(graph.filter(node => node.type === "Return").map(node => [node.text, node.edges]),
    [["return the matching sample", []], ["return", []]]);
  assert.deepEqual(graph[4].edges, [{id: 2}]);
});

const pen = {measureText: text => ({width: text.length * 8})};

test("block boundaries survive lowering a dead tail and a backward continuation", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active", body: [
    {type: "If", line: 2, condition: "cancel", body: [leave(3, 1), action(4, "dead")],
      or_branches: [{line: 5, condition: "done", body: [{type: "Return", line: 6}]}],
      otherwise: {line: 7, body: [action(8, "retry")]}}
  ]}]);
  assert.deepEqual(graph[0].block, {kind: "loop", end: 8, after: 0});
  assert.deepEqual(graph[1].block, {kind: "if", end: 8, after: 1,
    arms: [{start: 2, end: 4}, {start: 5, end: 6}, {start: 7, end: 8}]});
  const {contexts, boxes} = layoutFlowchart(JSON.parse(JSON.stringify(graph)), pen);
  assert.equal(boxes.has(4), false);
  assert.equal(contexts.owners.get(8).parent, contexts.blocks.get(2));
  assert.equal(contexts.blocks.get(2).parent, contexts.blocks.get(1));
  assert.equal(contexts.owners.get(0), contexts.root);
});

test("an earlier wide conditional does not push a subsequent loop's tracks outward", () => {
  const loop = {type: "ForEach", line: 10, item: "figure", body: [action(11, "review")]};
  const wide = {type: "If", line: 1, condition: "a", body: [
    {type: "If", line: 2, condition: "b", body: [
      {type: "If", line: 3, condition: "c", body: [action(4, "collect")]},
    ]},
  ]};
  const rails = body => layoutFlowchart(buildGraph([...body, loop, action(12, "finish")]), pen)
    .routes.filter(r => r.edge && [10, 11].includes(r.source.row.nodes[0].id)).map(r => r.points.map(([x]) => x));
  assert.deepEqual(rails([wide]), rails([]));
});

test("nested alternatives and named jumps have deterministic, visibly distinct routes", () => {
  const jump = (line, i) => ({line, type: i % 2 ? "Continue" : "Leave", target_line: i < 2 ? 1 : 2});
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) {
    const graph = buildGraph([{type: "While", line: 1, condition: "outer", body: [
      {type: "ForEach", line: 2, item: "sample", body: [
        {type: "If", line: 3, condition: "skip", body: [jump(4, i)],
          or_branches: [{line: 5, condition: "retry", body: [jump(6, j)]}],
          otherwise: {line: 7, body: [action(8, "work")]}},
      ]}, action(9, "record"),
    ]}, action(10, "finish")]);
    const {boxes, routes} = layoutFlowchart(graph, pen);
    assert.deepEqual(routes.map(r => r.points), layoutFlowchart(graph, pen).routes.map(r => r.points));
    assert.equal(routes.filter(r => r.edge).length, graph.reduce((n, node) => n + node.edges.length, 0));
    const segments = [];
    for (const route of routes) for (const stroke of route.strokes ?? [route.points]) {
      for (let k = 1; k < stroke.length; k++) {
        const [x, y] = stroke[k - 1], [endX, endY] = stroke[k];
        if (x === endX && y === endY) continue;
        const vertical = x === endX, at = vertical ? x : y;
        assert.ok(vertical || y === endY);
        const lo = vertical ? Math.min(y, endY) : Math.min(x, endX);
        const hi = vertical ? Math.max(y, endY) : Math.max(x, endX);
        for (const box of boxes.values()) {
          const delta = Math.abs(at - (vertical ? box.x : box.mid));
          const half = (vertical ? box.width : box.height) / 2;
          if (delta >= half) continue;
          const size = (vertical ? box.height : box.width) / 2 * (box.decision ? 1 - delta / half : 1);
          const center = vertical ? box.mid : box.x;
          assert.ok(hi <= center - size || lo >= center + size, "wire enters a node");
        }
        for (const s of segments) {
          if (s.target === route.target) continue;
          if (vertical === s.vertical) assert.ok(at !== s.at || hi <= s.lo || s.hi <= lo, "unrelated wires overlap");
          else assert.ok(at <= s.lo || at >= s.hi || s.at <= lo || s.at >= hi, "unmarked crossing");
        }
        segments.push({vertical, at, lo, hi, target: route.target});
      }
    }
  }
});

test("an enclosing loop reserves both tracks outside a nested loop in the same column", () => {
  const graph = buildGraph([{type: "While", line: 1, condition: "active", body: [
    {type: "While", line: 2, condition: "retry", body: [action(3, "inspect")]},
    {type: "If", line: 4, condition: "finished", body: [leave(5, 1)]},
    action(6, "update"),
  ]}, action(7, "finish")]);
  const {boxes, routes} = layoutFlowchart(graph, pen);
  const xs = (line, label) => routes.find(r => r.source === boxes.get(line) && r.edge.label === label).points.map(([x]) => x);
  assert.ok(Math.min(...xs(1, "No")) < Math.min(...xs(2, "No")));
  assert.ok(Math.max(...xs(3)) < Math.max(...xs(6)));
  assert.ok(routes.every(r => !r.strokes && !r.rerouted));
});
