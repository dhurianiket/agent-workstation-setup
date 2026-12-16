---
name: vibe-workflow-5-stage
description: Staged "idea to working app" workflow (Research, PRD, Tech Design, agent setup, Build) for starting a new project or major product with an AI assistant. Use when the user wants to start a new app/site from an idea, asks for a PRD, MVP scope, tech design, or says "vibe workflow" or "5-stage". Not for small edits to an existing codebase.
---
# Vibe Workflow (5 stages)

Adapted from [KhazP/vibe-coding-prompt-template](https://github.com/KhazP/vibe-coding-prompt-template) (MIT, see `resources/LICENSE`). Each stage has a self-contained prompt in `resources/`. Run them in order; each produces a document the next one consumes.

| Stage | Prompt file | Input | Output (in the project) |
|---|---|---|---|
| 1. Research | `resources/part1-deepresearch.md` | The idea | `docs/research-<App>.md` |
| 2. Define MVP | `resources/part2-prd-mvp.md` | Research | `docs/PRD-<App>-MVP.md` |
| 3. Tech approach | `resources/part3-tech-design-mvp.md` | PRD | `docs/TechDesign-<App>-MVP.md` |
| 4. Agent setup | `resources/part4-notes-for-agent.md` | PRD + Tech Design | Agent instruction files (AGENTS.md / GEMINI.md etc.) |
| 5. Build | - | All docs | Working code checked against PRD acceptance criteria |

## How to run it
1. Read the prompt for the current stage and follow it as the assistant (ask its questions one stage at a time; do not skip ahead).
2. Save each result under `docs/` in the project before moving on.
3. Mark research findings that could not be verified as unverified and carry that into the PRD.
4. During Build, implement one PRD must-have at a time and verify its acceptance criteria before the next. Do not add features the PRD excludes.
5. For a single large feature inside an existing project, prefer the `prp-context-engineering` skill instead.

## Project rules always win
If the workspace already has rules (e.g. `GEMINI.md`), stage 4 must extend them, never overwrite them. Ask before creating or replacing any agent instruction file.
