import assert from "node:assert/strict";
import test from "node:test";
import {lowerControlFlow} from "../viewer/compiler.mjs";
import {buildGraph, layoutFlowchart} from "../viewer/flowchart.mjs";

const action = (line, text) => ({type: "Action", line, text});
test("definition-only files have no entry", () => {
  assert.deepEqual(lowerControlFlow([]), {entry: null, nodes: []});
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

test("conditions stack vertically with matching bodies beside them and the fallback below", () => {
  const graph = buildGraph([{type: "If", line: 1, condition: "missing",
    body: [action(2, "collect"), action(3, "measure")],
    or_branches: [{line: 4, condition: "stale", body: [{type: "Return", line: 5}]}],
    otherwise: {body: [action(7, "keep")]}}, action(8, "finish")]);
  assert.equal(graph.find(node => node.id === 4).text, "else if stale");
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

test("explicit and implicit returns are terminals on their respective paths", () => {
  const graph = buildGraph([{type: "If", line: 1, condition: "ready",
    body: [{type: "Return", line: 2, result: "the findings"}]}]);
  assert.deepEqual(graph[0].edges, [{id: 2, label: "Yes"}, {id: 0, label: "No"}]);
  assert.deepEqual(graph.slice(1).map(({type, text, edges}) => [type, text, edges]), [
    ["Return", "return the findings", []],
    ["Return", "return", []],
  ]);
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
    {type: "If", line: 2, condition: "cancel", body: [{type: "Return", line: 3}, action(4, "dead")],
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

test("nested alternatives have deterministic, visibly distinct routes", () => {
  for (const branch of ["Return", "Action"]) {
    const graph = buildGraph([{type: "While", line: 1, condition: "outer", body: [
      {type: "ForEach", line: 2, item: "sample", body: [
        {type: "If", line: 3, condition: "skip", body: [{type: branch, line: 4, text: "skip()"}],
          or_branches: [{line: 5, condition: "retry", body: [action(6, "retry()")]}],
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
    {type: "If", line: 4, condition: "finished", body: [{type: "Return", line: 5}]},
    action(6, "update"),
  ]}, action(7, "finish")]);
  const {boxes, routes} = layoutFlowchart(graph, pen);
  const xs = (line, label) => routes.find(r => r.source === boxes.get(line) && r.edge.label === label).points.map(([x]) => x);
  assert.ok(Math.min(...xs(1, "No")) < Math.min(...xs(2, "No")));
  assert.ok(Math.max(...xs(3)) < Math.max(...xs(6)));
  assert.ok(routes.every(r => !r.strokes && !r.rerouted));
});
