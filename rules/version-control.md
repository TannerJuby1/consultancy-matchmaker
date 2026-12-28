
# Version Control

## Commits

**Do not commit unless explicitly prompted.**

- Make file changes, run tests, and do the work.
- Use `git status`, `git diff`, and other inspection commands to verify changes.
- After completing a step or sub-step, ask the developer if they want to commit. Wait for their confirmation before committing.
- This gives the developer full control over when changes are committed and what gets included in each commit.
- For non-step work or intermediate changes, stop and wait for direction rather than prompting.

### Commit message format

Commit messages follow a step-based convention:

**For work on a master plan step:**
```
Step X: description of what was implemented
```

**For work on a sub-step:**
```
Step X.Y: description of what was implemented
```

**For step completion:**
```
Step X complete: description of verification or final state
```

**For non-step work:**
```
Verb/Action: what changed and why
```

Examples:
- `Step 1.3: database configuration, env loading, and fail-fast checks (TDD)`
- `Step 1 complete: code review passed, master plan updated`
- `Adds developmental gems and updates gitignore with local dev files`
- `Planning baseline: master plan, workflow skills, and rule library`

### Guidelines

- Keep messages concise but descriptive
- Include context about what changed (e.g., "TDD" if tests were written, component names, feature areas)
- Use present tense, imperative mood where natural
- One commit per logical unit of work per step
