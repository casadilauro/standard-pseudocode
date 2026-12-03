import assert from "node:assert/strict";
import test from "node:test";
import {documentLinks, follow, pageHref, readTrail, relativePath, routineLinks, targetHref} from "../viewer/procedure-tree.mjs";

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

test("IRL calls select a routine and preserve its file trail", () => {
  const root = ["examples/ai-scientist-v2.irl"];
  const href = targetHref(root, "study.irl#conduct_study");
  assert.equal(new URLSearchParams(href).get("routine"), "conduct_study");
  const child = readTrail(href);
  assert.deepEqual(child, [...root, "examples/study.irl"]);
  const local = targetHref(child, "#checkpoint_stage");
  assert.deepEqual(readTrail(local), child);
  assert.equal(new URLSearchParams(local).get("routine"), "checkpoint_stage");
  assert.deepEqual([...documentLinks({imports: [{name:"study"}]}, root[0])],
    [["examples/study.irl", "study.irl"]]);
});
