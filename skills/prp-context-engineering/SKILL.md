---
name: prp-context-engineering
description: Context-engineering workflow using PRPs (Product Requirements Prompts) to implement a feature in one pass. Use when the user wants to plan or build a non-trivial feature, says "write a PRP", "context engineering", "plan this feature first", or hands over an INITIAL.md feature request. Produces a research-backed PRP with executable validation gates, then implements and validates against it.
---
# PRP Context Engineering

Adapted from [coleam00/context-engineering-intro](https://github.com/coleam00/context-engineering-intro) (MIT, see `resources/LICENSE`). The idea: an AI agent only knows what is in its context, so research first, write that research into one PRP file, then implement against it with tests the agent can run itself.

## When to use
- Feature touches several files, an external API, or has non-obvious conventions.
- Skip for one-line fixes and trivial edits.

## Workflow

### 1. Feature request (`INITIAL.md`)
If the user has no feature file, create `INITIAL.md` from `resources/INITIAL.md` in the project root and fill in: FEATURE, EXAMPLES (files in the repo to mirror), DOCUMENTATION (URLs), OTHER CONSIDERATIONS (gotchas). Ask the user for missing details instead of guessing.

### 2. Generate the PRP
Follow `resources/generate-prp.md` (treat `$ARGUMENTS` as the feature file path):
1. Analyse the codebase for similar patterns, conventions and test style.
2. Research externally (library docs, examples, pitfalls) and include URLs.
3. Write the PRP from `resources/prp_base.md` to `PRPs/<feature-name>.md` in the project.
4. Validation gates must be commands that actually run in this project (lint, build, tests).
5. Finish with a confidence score (1-10) for one-pass success.

### 3. Execute the PRP
Follow `resources/execute-prp.md`: load the PRP, plan with a task list, implement, run every validation gate, fix and re-run until green, then re-read the PRP to confirm nothing was missed.

## Project rules always win
Project-level rules (e.g. a workspace `GEMINI.md`) override this skill. In the Deoyani OTT project that means vanilla CSS, no secrets in files, and running `npm run graphify:sync` before finishing.

## Notes
- The upstream commands were written for Claude Code (`TodoWrite`, "ULTRATHINK"); use this agent's own task/plan tools instead.
- `PRPs/` and `INITIAL.md` belong in the project being built, never in this skill folder.
