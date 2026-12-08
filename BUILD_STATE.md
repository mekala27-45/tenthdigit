# Build state

Where the build stands and what comes next. Updated at the end of every step.

## Now

Phase 1, the schedule and the benchmark. Step 1 done: workspace, gates, CI, state files, empty ledger.

Next: step 2, fetch workflows and digest locks for the schedule and the datasets.

## Steps

| Step | Subject | State |
|---|---|---|
| 1 | scaffold workspace, gates, ci, state files, empty ledger | done |
| 2 | fetch workflows and digest locks for schedule and datasets | next |
| 3 | schedule store with as of lookups, diffs and rate parser | |
| 4 | benchmark tracks, label audit, leakage tests, metrics | |
| 5 | baselines and precedent index with first results | |
| 6 | floor service with answer log | |
| 7 | mcp servers for schedule and precedents with conformance | |
| 8 | deploy service and boardui shell, verify live | |
| 9 | ledger, results, status note; tag v0.1.0 | |

## Skills present in the session

All the skills named in docs/SPEC.md section 3 are present: boardui, frontend-design, ui-ux-pro-max,
hallmark, dataviz, archify, humanizer, the engineering plugin (architecture, system-design,
testing-strategy, code-review, deploy-checklist, documentation, incident-response, tech-debt,
standup, debug), skill-creator, pdf, xlsx, pptx, video-making.

## Waiting on Ajay

Printed once at the start of the session. None of it blocks steps 1 to 7.

1. Repository secrets: one free model key (GEMINI_API_KEY or GROQ_API_KEY), KAGGLE_USERNAME,
   KAGGLE_KEY. CENSUS_API_KEY in Phase 5.
2. Neon: a free project named tenthdigit, its connection string as the secret DATABASE_URL.
3. Vercel: import the repository twice when the import steps are printed.
4. If the anonymous Hugging Face download fails in the fetch workflow, a free read token as the
   secret HF_TOKEN.
