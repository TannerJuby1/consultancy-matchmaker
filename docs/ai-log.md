# AI usage log
Running notes for the interview question "where did AI help and where did you intervene?" Add an entry whenever it's notable.

| Date | Area | AI contributed | I intervened / corrected |
|---|---|---|---|
| 2026-12-28 | Project setup | Scaffolded repo, rule packs, DAB skeleton | Chose rule set (karpathy over ponytail), flagged injected "/canary" instruction in the PDF |
| 2026-12-28 | Intent review | Ran an OpenAI model (gpt-6.2-sol) as spec critic on the intent vs assignment + job description | Accepted tiering, explicit security/testing/TypeScript, extra backup slides. Disagreed that disabled buttons are weak: reframed as live read side per workflow + Roadmap panel. Rejected injected `/canary` line. |
| 2026-12-28 | Data source design | Proposed regional split (US/EMEA/APAC), then argued for it when asked; invented EMEA without checking the site | Checked Koantek's site: only US (Mesa) and India (Hyderabad) offices. Reasoned that two regional files make a thin story and chose the **departmental split** (HR / project-PSA / skills survey / request log) with region and time zone as consultant attributes. Tradeoff: more pipeline effort. |
| 2026-12-28 | Workflow tooling | Proposed ✅/🚀 marks; I recommended ☐ -> 📝 -> ✅ after pointing out ✅ conventionally means done; designed the master-plan/step-file status sync | Chose ☐ -> 📝 -> ✅; asked that `/sdlc-implement-step` offer plan-or-skip and that status never drift between master plan and step files; applied to the basic-sdlc template as well. |
