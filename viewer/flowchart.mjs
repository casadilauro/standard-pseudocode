import {separateRoutes} from "./routing.mjs";
import {lowerControlFlow} from "./compiler.mjs?v=2";

export function buildGraph(body) {
  return lowerControlFlow(body).nodes;
}

function svg(tag, attributes = {}, text) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) el.setAttribute(name, value);
  if (text !== undefined) el.textContent = text;
  return el;
}

function wrap(text, width, pen) {
  const lines = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    const joined = line ? line + " " + word : word;
    if (pen.measureText(joined).width <= width) {
      line = joined;
      continue;
    }
    if (line) lines.push(line);
    line = "";
    for (const char of word) {
      if (line && pen.measureText(line + char).width > width) {
        lines.push(line);
        line = "";
      }
      line += char;
    }
  }
  return [...lines, line];
}

// Source spans survive lowering even when the last instruction is a jump or unreachable.
function blockContexts(graph) {
  const root = {start: 0, end: Infinity};
  const regions = [], blocks = new Map(), arms = new Map(), owners = new Map();
  for (const node of graph) {
    if (!node.block) continue;
    const block = {start: node.id, ...node.block};
    regions.push(block);
    blocks.set(node.id, block);
    for (const span of block.arms ?? []) {
      const arm = {...span, kind: "arm", after: block.after};
      regions.push(arm);
      arms.set(span.start, arm);
    }
  }
  regions.sort((a, b) => a.start - b.start || b.end - a.end);
  let owner = root;
  for (const region of regions) {
    while (owner.end < region.start) owner = owner.parent;
    region.parent = owner;
    owner = region;
  }
  owner = root;
  let next = 0;
  for (const [index, node] of graph.entries()) {
    const line = node.id || Infinity;
    while (next < regions.length && regions[next].start <= line) owner = regions[next++];
    while (owner.end < line) owner = owner.parent;
    owners.set(node.id, owner);
    owner.last = index;
    for (const edge of node.edges) {
      if (!edge.leaveLoop) continue;
      for (let region = owner; region && region.start > edge.leaveLoop; region = region.parent) {
        region.hasLeave = true;
      }
    }
  }
  for (const region of regions.reverse()) {
    if (region.last !== undefined) region.parent.last = Math.max(region.parent.last ?? -1, region.last);
  }
  return {root, regions, blocks, arms, owners};
}

// Join a skipped branch below its body, where a horizontal connector can cross the empty row gap.
function planBranchJoins(graph, boxes, arms) {
  const joins = new Map();
  for (let i = graph.length - 1; i >= 0; i--) {
    const node = graph[i];
    const end = arms.get(node.id)?.last;
    if (node.type !== "Decision" || end === undefined || end <= i) continue;
    const [yes, no] = node.edges;
    const box = boxes.get(node.id);
    const first = graph[i + 1], tail = graph[end];
    if (yes.id !== first.id || boxes.get(first.id).row !== box.row || box.exitPorts?.has(no)) continue;
    if (tail.edges.length !== 1 || tail.edges[0].id !== no.id || tail.edges[0].leave) continue;
    const target = boxes.get(no.id);
    if (target.mid > box.mid && graph[end + 1]?.id !== no.id) continue;
    const members = joins.get(tail) ?? [];
    members.push({box, edge: no});
    joins.set(tail, members);
  }

  for (const [tail, members] of joins) {
    const tailBox = boxes.get(tail.id);
    const target = boxes.get(tail.edges[0].id);
    // Reverse scan collected the inner guards first. Order the stems toward the shared outlet.
    const forward = target.mid > tailBox.mid;
    if (forward && target.x !== members.at(-1).box.x) continue;
    members.unshift({box: tailBox, edge: tail.edges[0]});
    if (!forward) members.reverse();
    for (const [i, {box, edge}] of members.entries()) {
      (box.joinPorts ??= new Map()).set(edge, {
        y: tailBox.row.bottom + 20,
        nextX: members[i + 1]?.box.x,
        nextEdge: members[i + 1]?.edge,
      });
    }
  }
}

export function layoutFlowchart(graph, pen) {
  const boxes = new Map();
  const lastInLane = new Map();
  const rows = [];
  const indices = new Map(graph.map((node, i) => [node.id, i]));
  const contexts = blockContexts(graph);
  const active = [];
  let nextRepeatHeader;
  for (const [i, node] of graph.entries()) {
    while (active.length && active.at(-1).end === i) active.pop();
    const repeatHeader = nextRepeatHeader;
    nextRepeatHeader = undefined;
    const lane = repeatHeader ? repeatHeader.lane - 1 : node.lane - active.length;
    const decision = node.type === "Decision";
    const width = decision ? 244 : node.type === "Return" && node.text === "return" ? 90 : 170;
    const lines = wrap(node.text, decision ? 148 : width - 20, pen);
    let height = Math.max(54, 22 + 21 * lines.length);
    if (decision) {
      // At each line's outer corners the sloped sides must still clear the text.
      for (const [j, line] of lines.entries()) {
        const offset = Math.abs(j - (lines.length - 1) / 2) * 21 + 13;
        height = Math.max(height, 2 * offset / (1 - (pen.measureText(line).width + 12) / width));
      }
      height = Math.max(82, Math.ceil(height));
    }
    const prev = graph[i - 1];
    const match = prev?.edges.find(edge => edge.label === "Yes");
    const alongside = match?.id === node.id && !match.leave && !match.continue && lane === boxes.get(prev.id).lane + 1;
    if (!alongside && !repeatHeader) rows.push({height: 0, nodes: []});
    const row = rows.at(-1);
    row.height = Math.max(row.height, height);
    if (repeatHeader) row.nodes.unshift(node);
    else row.nodes.push(node);
    const x = lane * 298;
    const box = {index: i, x, lane, width, height, lines, row, repeatHeader, text: node.text, left: x - width / 2, right: x + width / 2};
    const previous = lastInLane.get(lane);
    if (previous) previous.nextInLane = box;
    lastInLane.set(lane, box);
    boxes.set(node.id, box);
    if (decision) {
      const [yes, no] = node.edges;
      const matched = contexts.arms.get(node.id);
      const end = matched?.last + 1;
      // Keep an arm with a loop exit on the main column. Its bypass passes to the right of the arm.
      if (graph[i + 1]?.id === yes.id && graph[i + 1].lane === node.lane + 1 &&
          matched?.hasLeave && graph[end]?.id === no.id && !no.leave && !no.continue) {
        box.bypass = {edge: no};
        active.push({end});
      }
      // Give a completed arm its own way back to the loop when the fallback occupies its right side.
      const arm = active.at(-1);
      const tail = graph[i + 1];
      if (arm?.end === i + 2 && graph[arm.end].lane === node.lane &&
          yes.leaveLoop && !no.leave && !no.continue && tail?.id === no.id && tail.type === "Action" &&
          tail.edges[0].id === yes.leaveLoop && !tail.edges[0].leave) {
        const header = boxes.get(yes.leaveLoop);
        const neighbor = lastInLane.get(lane - 1);
        if (header?.lane === lane && (!neighbor || neighbor.index < header.index)) nextRepeatHeader = header;
      }
    }
  }

  let y = 24;
  for (const [index, row] of rows.entries()) {
    row.index = index;
    row.left = boxes.get(row.nodes[0].id).left;
    y += (row.nodes.length - 1) * 16;
    row.mid = y + row.height / 2;
    row.bottom = y + row.height;
    row.top = y;
    for (const [i, node] of row.nodes.entries()) {
      const box = boxes.get(node.id);
      box.departY = row.bottom + 8 + 32 * i;
      box.arriveY = row.top - 8 - 16 * i;
      box.decision = node.type === "Decision";
    }
    y = row.bottom + 48 + (row.nodes.length - 1) * 32;
  }
  for (const box of boxes.values()) {
    box.mid = box.row.mid;
    box.y = box.mid - box.height / 2;
    box.bottom = box.mid + box.height / 2;
  }
  const exitedLoops = new Set();
  for (const node of graph) {
    for (const edge of node.edges) if (edge.leaveLoop) exitedLoops.add(edge.leaveLoop);
  }
  const usesExitTrack = (node, edge) => edge.leaveLoop || (edge.label === "No" && exitedLoops.has(node.id));
  const exits = new Map();
  for (const [i, node] of graph.entries()) {
    const a = boxes.get(node.id);
    for (const edge of node.edges) {
      const b = boxes.get(edge.id);
      if (!usesExitTrack(node, edge)) {
        if (a.x === b.x && a.nextInLane?.mid < b.mid) {
          // A short loop needs only the space beside the rows it skips.
          let boundary = a.left;
          for (let j = i; j <= indices.get(edge.id); j++) {
            const row = boxes.get(graph[j].id).row;
            boundary = Math.min(boundary, row.left);
          }
          a.skipLeft = boundary;
        }
        continue;
      }
      const region = contexts.blocks.get(edge.leaveLoop ?? node.id) ?? contexts.root;
      const exit = exits.get(b) ?? {region, minY: b.arriveY - 10, maxY: b.arriveY - 10,
        firstRow: b.row.index, lastRow: b.row.index};
      // Separate the ports if both outcomes exit, or a neighbor occupies the left side.
      const down = a.row.nodes[0].id !== node.id ||
        (edge.label === "Yes" && usesExitTrack(node, node.edges[1]));
      const port = {down, y: down ? a.row.bottom + 16 : a.mid};
      (a.exitPorts ??= new Map()).set(edge, port);
      exit.firstRow = Math.min(exit.firstRow, a.row.index);
      exit.lastRow = Math.max(exit.lastRow, a.row.index);
      exit.minY = Math.min(exit.minY, port.y);
      exit.maxY = Math.max(exit.maxY, port.y);
      while (exit.region.start > region.start || exit.region.end < region.end) exit.region = exit.region.parent;
      exits.set(b, exit);
    }
  }
  planBranchJoins(graph, boxes, contexts.arms);
  for (const region of [contexts.root, ...contexts.regions]) {
    region.left = Infinity;
    region.right = -Infinity;
  }
  function include(region, left, right) {
    region.left = Math.min(region.left, left);
    region.right = Math.max(region.right, right);
  }
  for (const [id, box] of boxes) include(contexts.owners.get(id), box.left, box.right);
  for (const region of contexts.regions) include(region.parent, region.left, region.right);
  const layout = {boxes, exits, contexts, rows, height: y - 34};
  return {...layout, ...planRoutes(graph, layout)};
}

function planRoutes(graph, {boxes, exits, contexts, rows, height}) {
  let left = Infinity, right = -Infinity;
  for (const box of boxes.values()) {
    left = Math.min(left, box.left);
    right = Math.max(right, box.right);
  }
  const requests = [];
  function sideTrack(side, lo, hi, target, region, boundary) {
    const track = {side, lo, hi, target, region, boundary};
    requests.push(track);
    return track;
  }
  const routes = [];
  for (const [b, exit] of exits) {
    let boundary = exit.region.left;
    for (let i = exit.firstRow; i <= exit.lastRow; i++) boundary = Math.min(boundary, rows[i].left);
    const rail = sideTrack("left", exit.minY, exit.maxY, b, exit.region, boundary);
    exit.rail = rail;
    const turnY = b.arriveY - 10;
    routes.push({target: b, points: [[rail, exit.minY], [rail, exit.maxY]], trunk: true},
      {target: b, points: [[rail, turnY], [b.x, turnY], [b.x, b.y]], outlet: true});
  }
  for (const node of graph) {
    const a = boxes.get(node.id);
    for (const edge of node.edges) {
      const b = boxes.get(edge.id);
      const forward = b.mid > a.mid;
      const blocked = a.nextInLane && a.nextInLane.mid < b.mid;
      const matchExit = edge.label === "Yes" &&
        (edge.leave || edge.continue || node.edges.every(other => other.id === edge.id));
      let points, labelX, labelY;
      const port = a.exitPorts?.get(edge);
      const join = a.joinPorts?.get(edge);
      let region = contexts.owners.get(node.id);
      const loop = contexts.blocks.get(edge.id);
      if (!forward && loop?.kind === "loop" && node.id <= loop.end && node.id >= loop.start) region = loop;
      else while (region.parent && region.after === edge.id && region.parent.after === edge.id) region = region.parent;
      if (join && join.nextX !== undefined) {
        points = [[a.x, a.bottom], [a.x, join.y], [join.nextX, join.y]];
        labelX = a.x - 16;
        labelY = a.bottom + 20;
      } else if (port) {
        const rail = exits.get(b).rail;
        const {down, y: startY} = port;
        points = down ? [[a.x, a.bottom], [a.x, startY], [rail, startY]] : [[a.left, startY], [rail, startY]];
        labelX = down ? a.x - 16 : a.left - 16;
        labelY = down ? a.bottom + 14 : startY - 8;
      } else if (a.bypass?.edge === edge) {
        const arm = contexts.arms.get(node.id);
        a.bypass.track = sideTrack("right", a.mid, b.mid, b, arm, arm.right);
        labelX = a.right + 16;
        labelY = a.mid - 8;
      } else if (a.repeatHeader === b) {
        const entryX = b.x - b.width / 4;
        const turnY = b.row.bottom + 16;
        points = [[a.x, a.y], [a.x, turnY], [entryX, turnY], [entryX, b.mid + b.height / 4]];
      } else if (a.row === b.row && b.repeatHeader) {
        points = [[a.left, a.mid], [b.right, b.mid]];
        labelX = (a.left + b.right) / 2;
        labelY = a.mid - 8;
      } else if (a.row === b.row && b.x > a.x) {
        points = [[a.right, a.mid], [b.left, b.mid]];
        labelX = (a.right + b.left) / 2;
        labelY = a.mid - 8;
      } else if (forward && !blocked && !matchExit && a.x === b.x) {
        points = [[a.x, a.bottom], [b.x, b.y]];
        labelX = a.x - 16;
        labelY = a.bottom + 20;
      } else if (forward && !blocked && !matchExit && b.x > a.x &&
                 b.row.nodes[0].id === edge.id) {
        points = [[a.x, a.bottom], [a.x, b.mid], [b.left, b.mid]];
        labelX = a.x - 16;
        labelY = a.bottom + 20;
      } else {
        const side = forward && a.x === b.x && !matchExit ? "left" : "right";
        const lo = Math.min(a.row.top, b.row.top), hi = Math.max(a.row.bottom, b.row.bottom);
        const boundary = side === "left" ? Math.min(region.left, a.skipLeft ?? a.left, b.left) : Math.max(region.right, b.right);
        const rail = sideTrack(side, lo, hi, b, region, boundary);
        const outermost = side === "right" ? a.row.nodes.at(-1) : a.row.nodes[0];
        const down = Boolean(join) || outermost.id !== node.id || (edge.label === "No" && !forward);
        const startY = join?.y ?? (down ? a.row.bottom + 16 : a.mid);
        points = down ? [[a.x, a.bottom], [a.x, startY]] : [[a[side], startY]];
        points.push([rail, startY]);
        const targetOutside = side === "right" ? b.row.nodes.at(-1) : b.row.nodes[0];
        if (!forward && a !== b && targetOutside.id === edge.id) {
          points.push([rail, b.mid], [b[side], b.mid]);
        } else {
          const above = b.row.top - 18;
          points.push([rail, above], [b.x, above], [b.x, b.y]);
        }
        labelX = down ? a.x - 16 : a[side] + (side === "left" ? -16 : 16);
        labelY = down ? a.bottom + 14 : startY - 8;
      }
      routes.push({source: a, target: b, edge, points, labelX, labelY,
        owner: port ? exits.get(b).region : region, joins: join?.nextEdge, exit: port && exits.get(b)});
    }
  }
  // Resolve every request together, including exit trunks. A parent must clear
  // the actual child tracks even when its header is the first node in the graph.
  const insideOut = new Map([...contexts.regions, contexts.root].map((region, i) => [region, i]));
  requests.sort((a, b) => insideOut.get(a.region) - insideOut.get(b.region) || a.lo - b.lo);
  const occupied = new Map();
  for (const track of requests) {
    const {side, region, lo, hi, target} = track;
    const rightward = side === "right";
    const bound = rightward ? Math.max : Math.min;
    const direction = rightward ? 1 : -1;
    let x = bound(region[side], track.boundary) + direction * 32;
    while (occupied.get(x)?.some(other => other.target !== target && other.lo <= hi && lo <= other.hi)) x += direction * 16;
    track.x = x;
    if (!occupied.has(x)) occupied.set(x, []);
    occupied.get(x).push(track);
    for (let parent = region.parent; parent; parent = parent.parent) parent[side] = bound(parent[side], x);
  }
  for (const exit of exits.values()) exit.rail = exit.rail.x;
  for (const route of routes) {
    const {source: a, target: b, edge} = route;
    if (a?.bypass && a.bypass.edge === edge) {
      const rail = a.bypass.track.x, above = b.row.top - 18;
      a.bypass.rail = rail;
      route.points = b.left > rail && b.row.nodes[0].id === edge.id
        ? [[a.right, a.mid], [rail, a.mid], [rail, b.mid], [b.left, b.mid]]
        : [[a.right, a.mid], [rail, a.mid], [rail, above], [b.x, above], [b.x, b.y]];
    } else {
      route.points = route.points.map(([x, y]) => [x.x ?? x, y]);
    }
  }
  separateRoutes(routes, boxes);
  for (const route of routes) {
    for (const [x, y] of route.points) {
      height = Math.max(height, y + 12);
      left = Math.min(left, x);
      right = Math.max(right, x);
    }
  }
  left -= 16;
  right += 16;
  return {routes, left, right, height};
}

export function siblingHref(sourcePath, target) {
  const directory = sourcePath.slice(0, sourcePath.lastIndexOf("/") + 1);
  return "?" + new URLSearchParams({file: directory + target});
}

export function drawFlowchart(graph, sourcePath = "", hrefFor = target => siblingHref(sourcePath, target)) {
  const chart = svg("svg", {role: "group", "aria-label": "Procedure flowchart"});
  const marker = svg("marker", {id: "arrow", viewBox: "0 0 8 8", refX: 8, refY: 4,
    markerWidth: 8, markerHeight: 8, orient: "auto", markerUnits: "userSpaceOnUse"});
  marker.append(svg("path", {d: "M0 0 L8 4 L0 8 Z", fill: "currentColor"}));
  const defs = svg("defs");
  defs.append(marker);
  const wires = svg("g");
  chart.append(defs, wires);
  const pen = document.createElement("canvas").getContext("2d");
  pen.font = "16px system-ui";
  const {boxes, routes, left, right, height: chartHeight} = layoutFlowchart(graph, pen);
  for (const node of graph) {
    const box = boxes.get(node.id);
    const {x, width, height, lines} = box;
    const attributes = {id: "step-" + node.id, "aria-label": node.text};
    const group = node.target
      ? svg("a", {...attributes, href: hrefFor(node.target), class: "routine-link",
          "aria-label": `${node.text} (open ${node.target})`})
      : svg("g", {...attributes, tabindex: -1, role: "group"});
    if (node.type === "Action" && !node.target) {
      group.setAttribute("data-action-line", node.id);
      group.setAttribute("tabindex", "0");
      group.setAttribute("role", "button");
      group.setAttribute("aria-label", `Select line ${node.id} · ${node.text}`);
    }
    const title = node.target ?? node.text;
    group.append(svg("title", {}, node.id ? `Line ${node.id} · ${title}` : "Implicit return"));
    if (node.type === "Decision") {
      group.append(svg("polygon", {fill: "#fff1b8", stroke: "currentColor", "stroke-width": 1.4,
        points: `${x},${box.y} ${box.right},${box.mid} ${x},${box.bottom} ${box.left},${box.mid}`}));
    } else {
      group.append(svg("rect", {x: box.left, y: box.y, width, height, rx: node.type === "Return" ? 27 : 0}));
    }
    const label = svg("text", {"text-anchor": "middle"});
    lines.forEach((line, i) => label.append(svg("tspan", {x, y: box.mid + (i - (lines.length - 1) / 2) * 21 + 5}, line)));
    group.append(label);
    chart.append(group);
  }

  for (const route of routes) {
    const {source, target, edge, points, labelX, labelY} = route;
    const wire = edge?.leave || edge?.continue ? svg("a", {href: "#step-" + edge.id}) : svg("g");
    if (edge) wire.append(svg("title", {}, `${source.text} → ${edge.label ? edge.label + " → " : ""}${target.text}`));
    const strokes = route.strokes ?? [points];
    for (const [i, stroke] of strokes.entries()) {
      const arrow = !route.trunk && i === strokes.length - 1;
      wire.append(svg("polyline", {points: stroke.map(p => p.join(",")).join(" "),
        ...(arrow && {"marker-end": "url(#arrow)"})}));
    }
    if (edge?.label) wire.append(svg("text", {x: labelX, y: labelY, class: "edge-label", "text-anchor": "middle"}, edge.label));
    wires.append(wire);
  }
  const width = right - left;
  chart.setAttribute("viewBox", `${left} 0 ${width} ${chartHeight}`);
  chart.style.width = `calc(clamp(${Math.ceil(width * .85)}px, 100%, ${width}px) * var(--preview-scale, 1))`;
  return chart;
}
