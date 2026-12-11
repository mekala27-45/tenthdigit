> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Results

Rendered from results/manifest.json, which is built from evidence/ledger.yaml and the results each
step saved. Nothing here is typed by hand.

## Definition of done

9 of 29 done.

| Item | Phase | Status | What | Evidence |
|---:|---:|---|---|---|
| 1 | 1 | done | Every release since 2024 is stored; an as of lookup is tested on three known changes | results/schedule/store.json |
| 2 | 1 | not done | Three tracks defined; label audit and leakage tests pass | none yet |
| 3 | 1 | not done | Baselines scored with intervals beside the published numbers | none yet |
| 4 | 1 | not done | The floor answers with quoted lines and precedents, and abstains | results/service/floor.json |
| 5 | 1 | done | Tool servers pass conformance | results/conformance.json |
| 6 | 1 | not done | Service and shell are live; verify-live wrote evidence; v0.1.0 | none yet |
| 7 | 2 | not done | The desk returns a typed decision; the verifier catches a wrong quote | results/desk/demo.json |
| 8 | 2 | not done | A case pauses for a fact and for approval, and resumes after a restart | results/desk/demo.json |
| 9 | 2 | not done | Skills load on demand and pass their evals | results/skills/evals.json |
| 10 | 2 | not done | Scenario set, red team and trajectory checks pass from recordings | results/desk/scenarios.json |
| 11 | 2 | not done | Traces and cost per decision are recorded | results/traces/desk-demo.parquet, results/desk/demo.json |
| 12 | 2 | not done | The workbench renders typed views; floor against desk is written; v0.2.0 | web/public/data/desk-session.json, results/bench/floor_vs_desk.json |
| 13 | 3 | not done | A free GPU job trained the retriever and the heading model | none yet |
| 14 | 3 | not done | The small language model ran quantized on a processor | none yet |
| 15 | 3 | not done | Calibration, the abstain threshold and its interior test | none yet |
| 16 | 3 | not done | The ladder and the cascade tables; the default changed or stayed, with the reason | none yet |
| 17 | 3 | not done | Error analysis from 100 read errors; model cards; transfer test; v0.3.0 | none yet |
| 18 | 4 | done | The duty engine cites a line for every figure; not modeled list | results/duty/sweep.json |
| 19 | 4 | done | Simulated catalog and entries with planted cases | data/sim/summary.json |
| 20 | 4 | done | Refund rules load only with sources; the engine matches the worked examples | rules/refunds/sources.json, results/refunds/eval.json |
| 21 | 4 | done | The upload file validates; the agent refuses to submit | results/refunds/desk.json |
| 22 | 4 | not done | The watch job ran on a schedule and opened a real pull request | results/watch/briefs |
| 23 | 4 | done | Replay scores on the 2026 releases; v0.4.0 | results/watch/replay.json |
| 24 | 5 | done | The plan hash predates the analysis; each estimator passed its simulator | results/study/plan.json, results/study/simulator.json |
| 25 | 5 | not done | Three questions answered in neutral words with intervals | none yet |
| 26 | 5 | not done | Study page, notebooks and workbook | kaggle/study/q1_effective_and_statutory.ipynb |
| 27 | 5 | done | Engagement documents, memo, diagrams, doors, skills map | engagement/memo.md, docs/skills-map.md |
| 28 | 5 | not done | Practice folder ready; demo video linked | practice/README.md |
| 29 | 5 | not done | All gates pass; nothing claims what the ledger lacks; v1.0.0 | none yet |

## Ledger

22 ran, 14 local only,
21 not built.

| Capability | Phase | Status | Date | Evidence |
|---|---:|---|---|---|
| Schedule store: every release since 2024, as of any date | 1 | ran | 2026-12-08 | results/schedule/store.json |
| As of lookups tested on three pinned known changes | 1 | ran | 2026-12-08 | results/schedule/store.json |
| Schedule fetch with digest lock, resumed on a second run | 1 | ran | 2026-12-08 | results/fetch/schedule.json |
| HSCodeComp fetch with digest lock | 1 | ran | 2026-12-08 | results/fetch/datasets.json |
| ATLAS fetch with digest lock | 1 | not built | not available | not available |
| Benchmark tracks A, B and C defined | 1 | not built | not available | not available |
| Label audit against the schedule, Track A | 1 | not built | not available | not available |
| Label audit against the schedule, Track B | 1 | ran | 2026-12-08 | results/bench/track_b.json |
| Leakage tests, Track A | 1 | not built | not available | not available |
| Leakage check on Track B: inputs naming their own code | 1 | ran | 2026-12-08 | results/bench/track_b.json |
| Baselines on Track A with bootstrap intervals | 1 | not built | not available | not available |
| Schedule search baseline on Track B at four and six digits | 1 | ran | 2026-12-08 | results/bench/track_b.json |
| Floor service: quoted lines, abstains, answer log | 1 | ran | 2026-12-08 | results/service/floor.json |
| Floor with the precedent index loaded | 1 | not built | not available | not available |
| MCP servers for schedule and precedents pass conformance | 1 | ran | 2026-12-08 | results/conformance.json |
| Service deployed | 1 | not built | not available | not available |
| BoardUI shell deployed | 1 | not built | not available | not available |
| verify-live wrote evidence | 1 | not built | not available | not available |
| Provider router with daily budgets, cassettes and a dated price book | 2 | local only | 2026-12-11 | results/providers/router.json |
| Desk returns a typed decision | 2 | local only | 2026-12-11 | results/desk/demo.json |
| Verifier catches a wrong quote | 2 | local only | 2026-12-11 | results/desk/demo.json |
| Pause for a fact and for approval, resume after restart | 2 | local only | 2026-12-11 | results/desk/demo.json |
| Runtime skills load on demand and pass evals | 2 | local only | 2026-12-11 | results/skills/evals.json |
| Sixty desk scenarios from recordings | 2 | local only | 2026-12-11 | results/desk/scenarios.json |
| Forty red team cases | 2 | local only | 2026-12-11 | results/desk/scenarios.json |
| Trajectory checks | 2 | local only | 2026-12-11 | results/desk/scenarios.json |
| Traces with generative AI attributes | 2 | local only | 2026-12-11 | results/traces/desk-demo.parquet |
| Cost per decision with a shadow price | 2 | local only | 2026-12-11 | results/desk/demo.json |
| Workbench renders typed views with approval | 2 | local only | 2026-12-11 | web/public/data/desk-session.json |
| Floor against desk on the test rows | 2 | ran | 2026-12-11 | results/bench/floor_vs_desk.json |
| Retriever fine tuned with hard negatives on a free GPU | 3 | not built | not available | not available |
| Heading model fine tuned on a free GPU | 3 | not built | not available | not available |
| Small language model with LoRA, quantized, on a processor | 3 | not built | not available | not available |
| Calibration, conformal sets, abstain threshold, interior test | 3 | not built | not available | not available |
| Quantization ladder: accuracy, latency, cost | 3 | not built | not available | not available |
| Cascade with measured stages | 3 | not built | not available | not available |
| Error analysis from 100 read errors | 3 | not built | not available | not available |
| Model cards | 3 | not built | not available | not available |
| Transfer test on HSCodeComp | 3 | not built | not available | not available |
| Duty engine citing a line for every figure | 4 | ran | 2026-12-11 | results/duty/sweep.json |
| Simulated catalog, entries and planted cases | 4 | ran | 2026-12-11 | data/sim/summary.json |
| Refund rules as cited data | 4 | ran | 2026-12-11 | rules/refunds/sources.json |
| Refund engine matches worked examples | 4 | ran | 2026-12-11 | results/refunds/eval.json |
| Upload file builder validates | 4 | ran | 2026-12-11 | results/refunds/desk.json |
| Refund agent refuses to submit | 4 | ran | 2026-12-11 | results/refunds/desk.json |
| Refunds page shows the desk run | 4 | local only | 2026-12-11 | web/public/data/refunds.json |
| Watch job ran on a schedule and opened a pull request | 4 | local only | 2026-12-11 | results/watch/briefs |
| Watch replay over the 2026 releases | 4 | ran | 2026-12-11 | results/watch/replay.json |
| Registered study plan with hash | 5 | ran | 2026-12-11 | results/study/plan.json |
| Each estimator proven on a simulator | 5 | ran | 2026-12-11 | results/study/simulator.json |
| Three study questions answered with intervals | 5 | not built | not available | not available |
| Study page, notebooks and workbook | 5 | local only | 2026-12-11 | kaggle/study/q1_effective_and_statutory.ipynb |
| Engagement documents, memo and deck | 5 | ran | 2026-12-11 | engagement/memo.md |
| Doors, diagrams and skills map | 5 | ran | 2026-12-11 | docs/skills-map.md |
| Practice folder with checkers | 5 | ran | 2026-12-11 | practice/README.md |
| Demo video | 5 | not built | not available | not available |
| All gates pass on the release | 5 | not built | not available | not available |
