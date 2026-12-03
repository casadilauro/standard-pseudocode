import {pageHref} from "./procedure-tree.mjs";

export function createFileExplorer(root) {
  const folders = new Map();
  const links = new Map();
  let active;

  function registerFolder(path, list, details) {
    let pending;
    function load() {
      if (pending) return pending;
      pending = fetch("/files?" + new URLSearchParams({dir: path})).then(async response => {
        if (!response.ok) throw new Error();
        const entries = await response.json();
        list.replaceChildren();
        const prefix = path ? path + "/" : "";
        for (const name of entries.folders) {
          const item = document.createElement("li");
          const folder = document.createElement("details");
          const label = document.createElement("summary");
          const children = document.createElement("ul");
          label.textContent = name;
          folder.append(label, children);
          item.append(folder);
          list.append(item);
          registerFolder(prefix + name, children, folder);
        }
        for (const name of entries.files) {
          const file = prefix + name;
          const item = document.createElement("li");
          const link = document.createElement("a");
          link.href = pageHref([file]);
          link.textContent = name;
          link.title = file;
          item.append(link);
          list.append(item);
          links.set(file, link);
        }
        if (!list.childElementCount) list.append(message("No IRL files"));
      }).catch(() => {
        pending = undefined;
        list.replaceChildren(message("Could not read this folder."));
      });
      return pending;
    }
    folders.set(path, {details, load});
    details?.addEventListener("toggle", () => { if (details.open) load(); });
  }

  function message(text) {
    const item = document.createElement("li");
    item.textContent = text;
    return item;
  }

  registerFolder("", root);
  return async function selectFile(path) {
    links.get(active)?.removeAttribute("aria-current");
    active = path;
    let parent = "";
    await folders.get(parent).load();
    for (const part of path.split("/").slice(0, -1)) {
      if (active !== path) return;
      parent = parent ? parent + "/" + part : part;
      const folder = folders.get(parent);
      if (!folder) return;
      folder.details.open = true;
      await folder.load();
    }
    if (active === path) links.get(path)?.setAttribute("aria-current", "page");
  };
}
