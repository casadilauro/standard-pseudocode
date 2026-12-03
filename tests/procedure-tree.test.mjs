import assert from "node:assert/strict";
import test from "node:test";
import {follow, pageHref, readTrail, relativePath, routineLinks} from "../viewer/procedure-tree.mjs";

test("linked actions across branches form ordered, distinct document pages", () => {
  const action = (text, target) => ({type: "Action", text, target});
  const body = [{body: [action("prepare", "stage/prepare.spe")],
    or_branches: [{body: [action("prepare again", "./stage/prepare.spe")]}],
    otherwise: {body: [action("finish", "../finish.spe")]}}];
  assert.deepEqual([...routineLinks(body, "study/root.spe")], [
    ["study/stage/prepare.spe", "prepare"], ["finish.spe", "finish"],
  ]);
});

test("nested link URLs restore the root and a cycle returns to its ancestor", () => {
  const trail = ["", "R&D/study.spe", "R&D/check.spe"];
  assert.deepEqual(readTrail(pageHref(trail)), trail);
  assert.deepEqual(follow(trail, "R&D/study.spe"), trail.slice(0, 2));
  assert.equal(relativePath("root.spe", "../private.spe"), "../private.spe");
});
