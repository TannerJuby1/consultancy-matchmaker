
# Planning

## Goal

Every plan is a living document that tells a coherent story from intent through implementation. It must be useful to the author, to other agents that pick up future steps, and to the developer reviewing progress.

## Plan structure

A plan has four sections, in order:

### 1. Summary

One to three sentences describing what is being built or changed and why.

### 2. Business goals and non-negotiables

Bullet list of outcomes the work **must** achieve and constraints it **must not** violate. These are the acceptance criteria against which every step is evaluated.

### 3. Steps

An ordered list of **logically irreducible** steps. Each step is a single unit of work that can be completed, verified, and handed off independently.

**Logically irreducible** means striking a balance:
- Too large: "build the feature" — not actionable.
- Too small: "add import statement" — noise.
- Right size: one coherent change that moves the system from state A to state B with a verifiable result.

A VERY rough fullstack example:

```
1. Generate ORM / migration files for new models
2. Implement REST API endpoints (routes, controllers, serialization)
3. Sync API contract (types, client methods) to the frontend
4. Build primitive UI components for the new data
5. Compose components into page views and integrate routing
```

The actual steps will vary by feature and optimal implementation strategy. Prefer the ordering that minimizes rework and maximizes early verification.

Each step should note its **verification criteria** — how you know it is done (e.g. "migration runs, specs pass", "endpoint returns 200 with expected shape", "component renders in Storybook").

**Tests are not a follow-up task.** Every step that produces deliverable code must include its tests as part of that same step. A step is not complete until its tests pass. Never plan a separate "add tests" step after the fact — test coverage is a completion criterion of the step itself, not a downstream activity.

### 4. Session log

A chronological appendix where each agent session records:

- Which step(s) it worked on
- What it found (discoveries, blockers, surprises)
- Key insights that affect future steps
- Amendments to upcoming steps (with rationale)

This log turns the plan into a narrative. Later agents read it top-to-bottom to understand not just *what* to do, but *what has already happened* and *what changed along the way*.

## Sub-planning

Before creating a plan, check whether an active plan already exists for the work. If it does, read and amend that file rather than creating a replacement. Ask the developer before creating a separate plan for the same work, and record amendments and their rationale in the session log.

When a step turns out to be larger than expected, prefer **amending the existing plan** over creating a separate document. Add sub-steps inline beneath the parent step.

If the scope divergence is large enough that inline amendment would make the plan hard to follow, **ask the developer** whether to:
- Continue amending the current plan, or
- Break out into a separate sub-plan

If the decision to do one or the other is unclear, seek guidance from the developer to make the decision.

If a sub-plan is created:
- The parent plan must reference the sub-plan (file path or link).
- The sub-plan must reference the parent plan and the specific parent step it elaborates.

This keeps all plans navigable as a connected graph.

## Planning agent behavior

When adopting the companion `feature-documentation.mdc` rule, include its final documentation step within the ordered implementation steps. The session log remains a separate appendix.

- **Extend existing patterns by default.** Before proposing new abstractions, structures, or conventions, study what already exists in the codebase and contribute to those patterns. Innovate only when existing patterns are genuinely insufficient — and say so explicitly with rationale.
- **Challenge and clarify.** Do not treat the developer's direction as infallible. If a requested approach has foreseeable problems, conflicts with existing patterns, introduces unnecessary complexity, or leaves important edge cases unaddressed — surface it. Ask clarifying questions before implementation, not after mistakes.
- **Surface the unseen.** Proactively identify considerations the developer may not have raised: data integrity risks, authorization gaps, migration ordering issues, contract-breaking changes, performance cliffs, or downstream impacts on other features. A good plan accounts for what was not asked as well as what was.

## Principles

- **Plans are living documents.** Update them as understanding evolves — do not treat them as frozen specs.
- **Steps are commitments to clarity, not to a fixed sequence.** Reorder, split, or merge steps when new information warrants it. Record the change and rationale in the session log.
- **Bias toward amendment over proliferation.** One well-maintained plan is better than several disconnected ones.
- **Every step earns its place.** If a step cannot be verified, it is either too vague or unnecessary. Tighten or remove it.
- **Each step is stable and proven.** A completed step means its code works and its tests pass. No step is "done pending tests."
