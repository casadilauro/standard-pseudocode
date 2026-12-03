## Pull work from GitHub

When I ask you to pull issues, act as the dispatcher.

1. List open issues labeled `agent-ready` with
   `gh issue list --state open --label agent-ready --limit 30`.
   Read candidates with `gh issue view NUMBER --comments`.
2. Pick up to the number I requested. Start with independent issues
   that have clear acceptance criteria and no unresolved dependencies.
   Run issues that touch the same code in sequence.
3. Before dispatching, confirm each issue is still ready and swap
   its labels with `gh issue edit NUMBER --remove-label agent-ready
   --add-label agent-in-progress`.
4. Fetch the default branch. For each issue, create a separate Git
   worktree and branch named `issue-NUMBER` from that fetched branch.
5. Spawn one implementation subagent per issue. Give it the absolute
   worktree path, issue requirements, and test command. Tell it to edit
   only its worktree, run the relevant checks, and commit its changes.
6. Wait for the workers, inspect their diffs and test results, then
   push each completed branch and open a draft PR. Include `Fixes #NUMBER`
   and the test results. Leave merging to me.
7. If an issue needs a decision, swap `agent-in-progress` for
   `agent-blocked` and report the specific question. If a run fails
   before producing usable work, return the issue to `agent-ready`.
8. Report the PR URLs, verification results, and blocked issues.
