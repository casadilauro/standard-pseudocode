// Keep unresolved leading ".." segments so the server can reject paths outside the project.
export function relativePath(parent, target) {
  const segments = parent.split("/").slice(0, -1);
  const path = [];
  for (const part of [...segments, ...target.split("/")]) {
    if (part === "." || part === "") continue;
    if (part === ".." && path.length && path.at(-1) !== "..") path.pop();
    else path.push(part);
  }
  return path.join("/");
}

export function follow(trail, path) {
  const ancestor = trail.indexOf(path);
  return ancestor < 0 ? [...trail, path] : trail.slice(0, ancestor + 1);
}

export function pageHref(trail, routine) {
  const query = new URLSearchParams();
  if (trail.at(-1)) query.set("file", trail.at(-1));
  for (const path of trail.slice(0, -1)) query.append("parent", path);
  if (routine !== undefined) query.set("routine", routine);
  return "?" + query;
}

export function targetHref(trail, target) {
  const [file, routine] = target.split("#");
  return pageHref(file ? follow(trail, relativePath(trail.at(-1), file)) : trail, routine);
}

export function readTrail(search) {
  const query = new URLSearchParams(search);
  return [...query.getAll("parent"), query.get("file") || ""].reduce(
    (trail, path) => follow(trail, relativePath("", path)), []);
}

export function routineLinks(body, parent) {
  const links = new Map();
  function visit(statements) {
    for (const step of statements) {
      if (step.type === "Action" && step.target) {
        const path = relativePath(parent, step.target);
        if (!links.has(path)) links.set(path, step.text);
      }
      if (step.body) visit(step.body);
      for (const branch of step.or_branches ?? []) visit(branch.body);
      if (step.otherwise) visit(step.otherwise.body);
    }
  }
  visit(body);
  return links;
}

export function documentLinks(doc, path) {
  if (!path.endsWith(".irl")) return routineLinks(doc.body, path);
  return new Map(doc.imports.map(({name}) => {
    const file = name + ".irl";
    return [relativePath(path, file), file];
  }));
}

export function drawTree(container, active, expanded, loadPage) {
  const currentHref = pageHref(active);
  function row(trail, title, cycle = false) {
    const path = trail.at(-1);
    const item = document.createElement("li");
    const line = document.createElement("div");
    const toggle = document.createElement("button");
    const link = document.createElement("a");
    const children = document.createElement("ul");
    link.textContent = title;
    link.title = path || title;
    const href = pageHref(trail);
    link.href = href;
    if (!cycle && href === currentHref) link.setAttribute("aria-current", "page");
    toggle.type = "button";
    toggle.hidden = true;
    line.append(toggle, link);
    item.append(line, children);
    if (!cycle) loadPage(path).then(page => {
      if (!item.isConnected) return;
      if (page.missing) link.title += " (undefined)";
      if (!page.links.size) return;
      toggle.hidden = false;
      function disclose() {
        const open = expanded.has(href);
        toggle.textContent = open ? "▾" : "▸";
        toggle.setAttribute("aria-expanded", String(open));
        toggle.setAttribute("aria-label", (open ? "Collapse " : "Expand ") + title);
        children.replaceChildren();
        if (open) {
          for (const [child, label] of page.links) {
            children.append(row(follow(trail, child), label, trail.includes(child)));
          }
        }
      }
      toggle.onclick = () => {
        if (expanded.has(href)) expanded.delete(href);
        else expanded.add(href);
        disclose();
      };
      disclose();
    });
    return item;
  }
  const root = active[0];
  container.replaceChildren(row([root], root.split("/").pop() || "Untitled procedure"));
}
