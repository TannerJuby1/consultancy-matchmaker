---
description: Build one MasterPlan step: plan, build, check, review, you try it, commit
agent: sdlc
---
Implement step $ARGUMENTS of the current story's `master-plan.md`.

**Preflight.** Find the story (the folder whose `branch:` is the current branch; else ask). If `master-plan.md` is not approved, stop and say so. If the previous step is not done, say so and ask.
Run `git status`: not on the story's branch means offer to switch (with approval; never commit elsewhere). List files already changed before the step as "not mine" (never stage or revert them);
if one is a file the step touches, stop and ask: commit it, stash it, or keep it as part of the step. Report how many commits `base_branch` is ahead; warn past 20 or if it touches this step's files.

1. **Step plan:** load `sdlc-step-plan`. **Gate.**
2. **Build, verify, review, correct, validate:** load `sdlc-implement-loop`. **Gate (the developer validates and approves).**
3. **Commit:** load `sdlc-commit`.
4. Say what the next command is (`/sdlc-implement-step <n+1>` or `/sdlc-finish`).
