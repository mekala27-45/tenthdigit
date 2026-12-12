# Build state

Where the build stands and what comes next. Updated at the end of every step.

## Now

All five phases are built as far as free data and no keys allow. 13 of the 29 done items in
RESULTS.md hold. Every item still open waits on something only Ajay can set: the ATLAS token, the
Census key, a model provider key, the setting that lets Actions open a pull request, the deploy
accounts, or the demo video. On 2026-12-12 a review of the newest scripts led to a tighter secret
scan, practice checkers that name a bad answer, and a refund range that counts interest not received.

## Steps

| Step | Subject | State |
|---|---|---|
| 1 | scaffold workspace, gates, ci, state files, empty ledger | done |
| 2 | fetch workflows and digest locks for schedule and datasets | done for the schedule and HSCodeComp; ATLAS blocked by Hugging Face (401 without a token) |
| 3 | schedule store with as of lookups, diffs and rate parser | done; ran on GitHub with dbt |
| 4 | benchmark tracks, label audit, leakage tests, metrics | code and fixture tests done; Track B audit and leakage ran; Track A waits on ATLAS |
| 5 | baselines and precedent index with first results | four baselines written and tested; schedule search ran on Track B; Track A scores and the precedent index wait on ATLAS |
| 6 | floor service with answer log | done; smoke run on the real store ran on GitHub; Postgres path waits on Neon |
| 7 | mcp servers for schedule and precedents with conformance | done; conformance ran on GitHub over three transports |
| 8 | deploy service and boardui shell, verify live | web shell built (home, lab, about) and built in CI; service container built in CI; deploy and verify-live wait on Vercel |
| 9 | ledger, results, status note; tag v0.1.0 | ledger, results and status note current; not tagged |

## Phase 2, started while Phase 1 waits on accounts

| Step | Subject | State |
|---|---|---|
| 10 | provider router, budgets, cassettes and price book | done local only; tests pass with a scripted model, no key set, no live call |
| 11 | runtime skills with evals and the load skill tool | done local only; nine skills grounded in release 2026HTSRev24, 90 cases pass the rule tier, behavior tier not recorded |
| 12 | desk graph with typed decision, verifier and pauses | done local only; floor reasoner on fixture rows, pauses checkpointed in SQLite and resumed after a restart, model fallback tested with a scripted model |
| 13 | scenario set, red team and regression gate | done local only; 60 scenarios and 40 red team cases on fixture rows, the floor is the only reasoner, red team 40 of 40, every trajectory allowed, CI fails on a drop |
| 14 | traces, viewer and cost per decision | done local only; spans on every desk turn stored as Parquet and shown on the traces page, cost and shadow price on every record, tested with a scripted model |
| 15 | workbench with typed views and approval | done local only; seven typed views from the desk, desk endpoints with a role check, the desk page replays four simulated cases; live mode waits on the deployed service |
| 16 | floor against desk on the test rows | ran on GitHub with the floor as the only reasoner; 25 rows, the desk decided none on its own, asked on 25 with text alone, and with attribute fields sent 3 to a person, asked on 18, refused 4; the hosted model run waits on a key |

## Phase 4, started while Phases 2 and 3 wait on keys

| Step | Subject | State |
|---|---|---|
| 25 | duty engine with cited measures and landed cost | engine ran on GitHub over 518 lines, six origins and four dates; every run priced; chapter 99 and its notes fetched as their own release; 7,477 measures applied, 1,338 by a footnote and 6,139 by cited scope rules for the fentanyl measures; reciprocal and Section 301 lines without a rule stay open; landed cost waits on the simulator |
| 26 | importer simulator with planted cases | Larkfield Home Supply from seed 45: 300 products, 480 entries priced by the duty engine as of each entry date, events, and 140 planted cases, ten for each outcome; catalog drawn from schedule lines until the Track A slice exists; CI rebuilds it from the seed |
| 27 | refund rules as cited data, engine, interest, examples | 18 rules, 11 primary with 21 quotes found on two CBP messages and the CBP interest rate notice, fetched as their own release, 7 secondary and labeled; the engine met 140 of 140 planted cases and gives 20 worked examples with the sums, dates and daily compounded interest written out |
| 28 | upload file builder, reconciliation, refund agent and page | builder validates the cited layout and splits at 9,999 rows; reconciliation names all five payment outcomes; the refund desk answers six plain questions from the engine, its ledger equals the engine to the cent, and 20 of 20 red team cases hold; the refunds page shows the run by route, with rule ids and the refusals |
| 29 | watch agent | scouts the live release list and two bounded Federal Register searches, ranks notices by rules, diffs the new release, reprices the 300 simulated products the day before and the day it starts, and writes a typed brief with candidate notices and a hand off to the desk queue; a measure that depends on facts gets no dollar figure; the daily job opens a pull request and an issue and never merges; replay of 2026HTSRev3 to 2026HTSRev4 ran locally |
| 30 | replay over the 2026 releases, watch page | 25 release pairs scored against the schedule diff: recall 46.3 percent and precision 100 percent over 1,390 product changes; every miss is a text change with no duty effect; all 644 named changes depend on facts, so none is priced; the watch page shows the scores, the misses and each brief |
| 31 | ledger, results, status note; tag v0.4.0 | ledger, results and status note current; the replay ran on GitHub and matched; not tagged, because no scheduled run has opened its own pull request: the repository does not let Actions open one |
| 32 | trade statistics, marts and the study simulator | study simulator built: each estimator on 100 simulated data sets with a known answer, all three pass the plan's criteria; Census fetch written for 531 family lines; its check of the plan's fields against the API ran on GitHub and passed; marts built and tested on synthetic tables, giving each question its input with every drop counted; the lines and a mart from them wait on the secret CENSUS_API_KEY |
| 33 | registered plan, three analyses, checks and cross check | plan registered with its digest before any data; the study refuses to run on a changed plan with no dated deviation; one dated deviation, made before any data, starts statutory rates in January 2024 where the store starts; the three analyses are written and run end to end on a synthetic mart with a planted answer, and the study-analyses workflow refuses real data when the plan or the simulator check fails; the run on trade statistics waits on CENSUS_API_KEY |
| 34 | study page, notebooks in ci, workbook with live formulas | study page built from the plan record and the simulator scores, in the navigation; one notebook per question, run in ci on the synthetic mart against its planted answer, and against the stored results when a mart of trade statistics is on disk; workbook written with one sheet per question, sums as inputs and the point figures as live formulas; on the synthetic mart it recalculates in LibreOffice with no formula error and its gap equals the analyses; the workbook from trade statistics waits on CENSUS_API_KEY |
| 35 | engagement documents, memo and readout deck | done: discovery, four dated decisions, security, rollout, risk register, runbook, cost, value, not in release one, portability, a one page memo and a readout deck, each a template rendered from the manifest and gated in continuous integration; the value estimate is a script the evaluate workflow checks |
| 36 | diagrams, readme with doors and skills map, review passes | done: eight doors and the skills map rendered from data with the ledger status of each piece of evidence, three mermaid diagrams on docs/architecture.md with the parts diagram in the readme, the readme names seven gates; a test checks every path and capability named |
| 37 | demo video, practice folder, owner issues | practice folder done with a checker for each of seven exercises and issues 3 to 9 assigned to Ajay; make demo runs the whole product on one machine and CI walks it; the script is docs/demo-script.md; recording the video is Ajay's |

## Next, in order

1. Done: ui-ux-pro-max ran over the three pages and the page number gate is in.
2. When HF_TOKEN exists: run fetch-data for datasets, read the ATLAS files, write the ATLAS adapter
   to their real fields, count the rows and report against the card, then run_track_a: slices,
   label audit, leakage, the four baselines with intervals beside the published numbers.
3. Build the precedent index from Track A train and load it in the floor and the precedents server.
4. When Vercel and Neon exist: import the two projects, set TENTHDIGIT_SERVICE_URL and
   TENTHDIGIT_WEB_URL as repository variables, run alembic against Neon, run verify-live.
5. Tag v0.1.0 when the Phase 1 definition of done holds.

## Cut so far

- Schedule note text search, the first Phase 1 cut: the archive JSON carries no note text, and line
  search covers the floor's need.
- The trace context check in conformance joins in Phase 2 with tracing.
- The refund file procedure skill joins in Phase 4 with the refund desk.
- The Postgres checkpointer joins when Neon exists; until then pauses are checkpointed in SQLite.
- The record-cassettes workflow is built and ends green with no key; it records the desk set the
  first time it runs with a free model key set as a repository secret.
- Views reach the page as JSON from the service, not as AG-UI events; the event stream joins with the
  BoardUI chat. The duty stack, change brief, refund summary and deadline list views join with the
  phases that build them.
- Playwright end to end on the desk page joins with the deploy; the session has no browser to run it.

## Skills

All skills named in docs/SPEC.md section 3 are present. Loaded this session: engineering standup
(for the status note), boardui and frontend-design (for the web shell). Loaded on 2026-12-11: ui-ux-pro-max, skill-creator. Not yet needed: hallmark, dataviz,
archify, humanizer, pdf, xlsx, pptx, video-making. The engineering testing-strategy,
code-review and deploy-checklist skills were not loaded this session; they are due before the test
plan, the v0.1.0 tag and the first deploy.

## Waiting on Ajay

1. HF_TOKEN: a free Hugging Face read token as a repository secret, after accepting the ATLAS dataset
   terms if the page asks.
2. Repository secrets: one free model key (GEMINI_API_KEY or GROQ_API_KEY), KAGGLE_USERNAME and
   KAGGLE_KEY. Needed from Phase 2.
3. Neon: a free project named tenthdigit, its connection string as the secret DATABASE_URL.
4. Vercel: import the repository twice (service from Dockerfile.vercel, web from web/), Hobby plan.
