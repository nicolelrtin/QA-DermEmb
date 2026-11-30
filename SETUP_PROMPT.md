# Prompt for Claude Code (paste after copying the files in this folder into the repo)

> I'm adding a sub-project for the QA-DermEmb literature analysis. I've copied in:
> - `.claude/agents/qa-dermemb-lit.md` (a subagent for this project);
> - `projects/qa-dermemb-lit/`: `CLAUDE.md` (project rules), `PLAN.md`, `DECISIONS.md`, `RELEASE_SPEC.md` (data contract with Claude Science, which produces the literature evidence). The literature data arrives in `projects/qa-dermemb-lit/exchange/`, a separate private git repo that this repo must gitignore.
>
> Please use the **qa-dermemb-lit** subagent for this and all later work on the literature project. It follows the root PROJECT.md and FINDINGS.md plus the project's CLAUDE.md.
>
> Tasks now:
> 1. Do **PLAN.md M0**:
>    - create the project skeleton;
>    - add the `.gitignore` entry for `projects/qa-dermemb-lit/exchange/`;
>    - add `config.yaml` with the grading parameters from CLAUDE.md;
>    - add a Makefile and empty test scaffolds (`test_release_schema.py`, `test_request_001.py`).
>
>    Don't build the analysis yet.
> 2. Check that the rules in `projects/qa-dermemb-lit/CLAUDE.md` don't conflict with the root PROJECT.md. If they do, tell me which ones and propose a fix; don't silently override either.
> 3. Find how pages are added to the website and note it in PLAN.md under M3 (path, build command). Don't change other pages.
> 4. Add a two-line pointer to this sub-project in the root PROJECT.md. Add nothing to FINDINGS.md yet.
>
> When done, I'll clone the exchange repo into `projects/qa-dermemb-lit/exchange/` with the interim release `lit_v0`, and we'll do M1. Ask me only if the repo structure makes any of this unclear.
