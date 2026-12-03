import assert from "node:assert/strict";
import test from "node:test";
import {pageHref, relativePath, targetHref} from "../viewer/file-tree.mjs";

test("IRL calls open sibling and local routines directly", () => {
  const entry = "R&D/main.irl";
  const sibling = new URLSearchParams(targetHref(entry, "study.irl#conduct_study"));
  assert.equal(sibling.get("routine"), "conduct_study");
  assert.equal(sibling.get("file"), "R&D/study.irl");
  assert.equal(targetHref(entry, "#helper"), pageHref(entry, "helper"));
  assert.equal(targetHref("", "#helper"), "?routine=helper");
  assert.equal(relativePath("", "../private.irl"), "../private.irl");
});
