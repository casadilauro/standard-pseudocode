// Build each block backwards so a leave can point straight at the step after its loop.
export function lowerControlFlow(body) {
  if (!body.length) return {entry: null, nodes: []};
  const end = {id: 0};
  const nodes = new Map([[0, {id: 0, type: "Return", text: "return", lane: 0, edges: []}]]);
  const loopExits = new Map();
  function endOf(statements) {
    const line = statements.at(-1).line;
    return nodes.get(line)?.block?.end ?? line;
  }

  function decision(id, lane, text, test, yes, no) {
    nodes.set(id, {id, type: "Decision", text, test, lane,
      edges: [{...yes, label: "Yes"}, {...no, label: "No"}]});
  }

  function condition(node, lane, keyword, yes, no) {
    decision(node.line, lane, keyword + " " + node.condition, {kind: "condition", text: node.condition}, yes, no);
  }

  function block(statements, next, lane) {
    for (let i = statements.length - 1; i >= 0; i--) {
      const node = statements[i];
      if (node.type === "Leave") {
        next = {...loopExits.get(node.target_line), leave: node.line, leaveLoop: node.target_line};
        continue;
      }
      if (node.type === "Continue") {
        next = {id: node.target_line, continue: node.line};
        continue;
      }
      const id = node.line;
      if (node.type === "While" || node.type === "ForEach") {
        loopExits.set(id, next);
        const yes = block(node.body, {id}, lane);
        if (node.type === "ForEach") {
          decision(id, lane, `another ${node.item}?`, {kind: "nextItem", item: node.item}, yes, next);
        } else {
          condition(node, lane, "if", yes, next);
        }
        const end = endOf(node.body);
        nodes.get(id).block = {kind: "loop", end, after: next.id};
      } else if (node.type === "If") {
        const yes = block(node.body, next, lane + 1);
        let no = node.otherwise ? block(node.otherwise.body, next, lane + 1) : next;
        for (const branch of [...(node.or_branches ?? [])].reverse()) {
          const matched = block(branch.body, next, lane + 1);
          condition(branch, lane, "or if", matched, no);
          no = {id: branch.line};
        }
        condition(node, lane, "if", yes, no);
        const clauses = [node, ...(node.or_branches ?? [])];
        if (node.otherwise) clauses.push(node.otherwise);
        const arms = clauses.map(clause => ({
          start: clause.line ?? clause.body[0].line, end: endOf(clause.body),
        }));
        const end = arms.at(-1).end;
        nodes.get(id).block = {kind: "if", end, after: next.id, arms};
      } else if (node.type === "Return") {
        const text = node.result ? "return " + node.result : "return";
        nodes.set(id, {id, type: "Return", text, lane, edges: []});
      } else if (node.type === "Action") {
        const action = {id, type: "Action", text: node.text, lane, edges: [next]};
        if (node.target) action.target = node.target;
        nodes.set(id, action);
      } else {
        throw new TypeError(`Unknown statement type at line ${id}: ${node.type}`);
      }
      next = {id};
    }
    return next;
  }

  const entry = block(body, end, 0).id;
  const pending = [entry];
  const seen = new Set();
  while (pending.length) {
    const id = pending.pop();
    if (seen.has(id)) continue;
    seen.add(id);
    for (const edge of nodes.get(id).edges) pending.push(edge.id);
  }
  const chart = [...seen].filter(id => id !== 0).sort((a, b) => a - b).map(id => nodes.get(id));
  if (seen.has(end.id)) chart.push(nodes.get(end.id));
  return {entry, nodes: chart};
}
