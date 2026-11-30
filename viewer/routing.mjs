// Index by horizontal band so a straight sequence only inspects its neighboring rows.
class RowIndex {
  bands = new Map();

  add(item, top, bottom) {
    for (let band = Math.floor(top / 256); band <= Math.floor(bottom / 256); band++) {
      if (!this.bands.has(band)) this.bands.set(band, []);
      this.bands.get(band).push(item);
    }
  }

  *between(top, bottom) {
    const seen = new Set();
    for (let band = Math.floor(top / 256); band <= Math.floor(bottom / 256); band++) {
      for (const item of this.bands.get(band) ?? []) {
        if (!seen.has(item)) yield item;
        seen.add(item);
      }
    }
  }
}

function segments(points, route) {
  const result = [];
  for (let i = 1; i < points.length; i++) {
    const [x, y] = points[i - 1], [endX, endY] = points[i];
    const vertical = x === endX;
    const from = vertical ? y : x, to = vertical ? endY : endX;
    if (from === to) continue;
    result.push({route, i, vertical, at: vertical ? x : y, from, to,
      low: Math.min(from, to), high: Math.max(from, to), top: Math.min(y, endY), bottom: Math.max(y, endY)});
  }
  return result;
}

function entersBox(segment, box) {
  const {vertical, at, low, high} = segment;
  const across = vertical ? box.width : box.height;
  const distance = Math.abs(at - (vertical ? box.x : box.mid));
  if (distance >= across / 2) return false;
  const center = vertical ? box.mid : box.x;
  const radius = (vertical ? box.height : box.width) * (box.decision ? 0.5 - distance / across : 0.5);
  return low < center + radius - 1e-6 && high > center - radius + 1e-6;
}

function crossings(parts, obstacles, wires, record = false) {
  let count = 0;
  for (const s of parts) {
    for (const box of obstacles.between(s.top, s.bottom)) {
      if (entersBox(s, box)) return Infinity;
    }
    for (const other of wires.between(s.top, s.bottom)) {
      const shared = s.route.target === other.route.target;
      if (s.vertical === other.vertical) {
        if (s.at !== other.at || s.low > other.high || other.low > s.high) continue;
        if (shared && (s.low === other.high || other.low === s.high)) continue;
        const sameDirection = Math.sign(s.to - s.from) === Math.sign(other.to - other.from);
        if (shared && (sameDirection || s.route.trunk || other.route.trunk)) continue;
        return Infinity;
      }
      const h = s.vertical ? other : s, v = s.vertical ? s : other;
      if (h.at < v.low || h.at > v.high || v.at < h.low || v.at > h.high) continue;
      const dx = Math.min(v.at - h.low, h.high - v.at), dy = Math.min(h.at - v.low, v.high - h.at);
      if (shared && (dx === 0 || dy === 0)) continue;
      if (dx === 0 && dy === 0) return Infinity;
      count++;
      if (record) {
        // Interrupt the through-line. At an elbow the other wire has the clearance.
        const cut = dx >= 5 || dx > dy ? h : v;
        (cut.gaps ??= []).push(cut === h ? v.at : h.at);
      }
    }
  }
  return count;
}

function splitAtCrossings(route, parts) {
  if (!parts.some(part => part.gaps)) return;
  const strokes = [[]];
  for (const s of parts) {
    const point = t => s.vertical ? [s.at, t] : [t, s.at];
    const direction = Math.sign(s.to - s.from);
    strokes.at(-1).push(point(s.from));
    const gaps = [];
    for (const t of (s.gaps ?? []).map(at => direction * (at - s.from)).sort((a, b) => a - b)) {
      const radius = Math.min(4, t / 2, (s.high - s.low - t) / 2);
      const last = gaps.at(-1);
      if (last && last[1] >= t - radius) last[1] = Math.max(last[1], t + radius);
      else gaps.push([t - radius, t + radius]);
    }
    for (const [before, after] of gaps) {
      strokes.at(-1).push(point(s.from + direction * before));
      strokes.push([point(s.from + direction * after)]);
    }
  }
  strokes.at(-1).push(route.points.at(-1));
  route.strokes = strokes;
}

function face(box, x, bottom) {
  const inset = box.decision ? Math.abs(x - box.x) * box.height / box.width : 0;
  return bottom ? box.bottom - inset : box.y + inset;
}

// Keep each turn in its assigned gutter. If the nominal coordinate is occupied,
// take the middle of the widest free interval around it.
function vacant(value, radius, coordinates) {
  if (!coordinates.has(value)) return value;
  const low = value - radius, high = value + radius;
  const inside = [...coordinates].filter(x => x > low && x < high).sort((a, b) => a - b);
  let previous = low, widest = 0, chosen = value;
  for (const x of [...inside, high]) {
    if (x - previous > widest) {
      widest = x - previous;
      chosen = (previous + x) / 2;
    }
    previous = x;
  }
  return chosen;
}

// Reserve the preferred block routes first. A conflicting wire has a separate departure
// and arrival row, and can always go around the outside of the intervening boxes.
export function separateRoutes(routes, boxes) {
  const obstacles = new RowIndex(), wires = new RowIndex();
  for (const box of boxes.values()) obstacles.add(box, box.y, box.bottom);
  const byEdge = new Map(routes.filter(r => r.edge).map(r => [r.edge, r]));
  const planned = new Map();
  function plan(route) {
    if (planned.has(route)) return;
    const host = byEdge.get(route.joins);
    if (host) plan(host);
    let parts = segments(route.points, route);
    let best = host?.rerouted ? Infinity : crossings(parts, obstacles, wires);
    if (best && !route.trunk) {
      const a = route.source ?? route.target, b = route.target;
      const xs = new Set(), ys = new Set();
      const low = Math.min(a.row.top, b.arriveY - 14), high = Math.max(a.departY + 24, b.bottom);
      for (const s of wires.between(low, high)) {
        const along = s.vertical ? ys : xs;
        along.add(s.low).add(s.high);
        (s.vertical ? xs : ys).add(s.at);
      }
      const ty = vacant(b.arriveY, 4, ys);
      if (route.outlet) {
        const [[x, y]] = route.points;
        const endX = vacant(b.x, b.width / 4, xs);
        route.points = [[x, y], [x, ty], [endX, ty], [endX, face(b, endX, false)]];
        parts = segments(route.points, route);
      } else {
        const sy = vacant(a.departY + (route.edge.label === "No" ? 16 : 0), 4, ys);
        const limits = {left: Math.min(route.owner.left, b.left), right: Math.max(route.owner.right, b.right)};
        for (const box of obstacles.between(Math.min(sy, ty), Math.max(sy, ty))) {
          if (box.bottom < Math.min(sy, ty) || box.y > Math.max(sy, ty)) continue;
          limits.left = Math.min(limits.left, box.left);
          limits.right = Math.max(limits.right, box.right);
        }
        function consider(points) {
          const candidate = segments(points, route);
          const cost = crossings(candidate, obstacles, wires);
          if (cost >= best) return;
          best = cost;
          parts = candidate;
          route.points = points;
          route.rerouted = true;
          route.labelX = points[0][0] - 13;
          route.labelY = points[0][1] + 15;
        }
        // Keep normal incoming arrows at the top. Offset ports also leave room for a self-loop.
        const sides = route.edge.leave || route.exit ? ["left", "right"] : ["right", "left"];
        for (const sign of [-1, 1]) {
          const x = vacant(a.x + sign * a.width / 4, a.width / 10, xs);
          const start = [[x, face(a, x, true)], [x, sy]];
          if (route.exit) {
            const rail = route.exit.rail;
            consider([...start, [rail, sy], [rail, Math.max(route.exit.minY, Math.min(sy, route.exit.maxY))]]);
            if (!best) break;
            continue;
          }
          if (!best) break;
          for (const center of [b.x, b.x - b.width / 4, b.x + b.width / 4]) {
            const endX = vacant(center, b.width / 10, xs);
            const finish = [[endX, ty], [endX, face(b, endX, false)]];
            for (const side of sides) {
              const direction = side === "right" ? 1 : -1;
              let rail = limits[side] + direction * 32;
              // Distinct vertical tracks for unrelated destinations, including neighboring blocks.
              while (xs.has(rail)) rail += direction * 16;
              consider([...start, [rail, sy], [rail, ty], ...finish]);
              if (!best) break;
            }
            if (!best) break;
          }
          if (!best) break;
        }
      }
    }
    crossings(parts, obstacles, wires, true);
    for (const s of parts) wires.add(s, s.top, s.bottom);
    planned.set(route, parts);
  }
  for (const route of routes) if (route.trunk) plan(route);
  for (const route of routes) plan(route);
  for (const [route, parts] of planned) splitAtCrossings(route, parts);
}
