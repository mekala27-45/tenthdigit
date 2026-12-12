> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Tenthdigit

A customs desk for a simulated importer of home goods, built on public data.

The importer is Larkfield Home Supply. It is fictional. Its catalog, prices, suppliers and entries are
simulated from a fixed seed, and every screen that shows them says so.

The desk does three jobs:

- It proposes the ten digit tariff code for a product, with quoted schedule text and public
  precedents, or it refuses and names the missing fact.
- It watches the tariff schedule and the Federal Register and tells the importer what changed for
  its own catalog, in dollars.
- It prepares refund claims for the tariffs the Supreme Court ruled against in February, with
  deadlines, for a person to file. It never files anything itself.

Behind the agents sit a schedule store that answers as of any date, a trained classifier with a
measured ladder of models, and a registered study of what the tariff changes did to trade.

## Status

13 of the 29 items in the definition of done are done.
The ledger holds 57 capabilities: 30 ran in a
workflow, 6 ran locally only, and 21
are not built yet. A capability counts as ran only when a GitHub Actions run left its evidence file.

| Item | Phase | Status | What | Evidence |
|---:|---:|---|---|---|
| 1 | 1 | done | Every release since 2024 is stored; an as of lookup is tested on three known changes | results/schedule/store.json |
| 2 | 1 | not done | Three tracks defined; label audit and leakage tests pass | none yet |
| 3 | 1 | not done | Baselines scored with intervals beside the published numbers | none yet |
| 4 | 1 | not done | The floor answers with quoted lines and precedents, and abstains | results/service/floor.json |
| 5 | 1 | done | Tool servers pass conformance | results/conformance.json |
| 6 | 1 | not done | Service and shell are live; verify-live wrote evidence; v0.1.0 | none yet |
| 7 | 2 | done | The desk returns a typed decision; the verifier catches a wrong quote | results/desk/demo.json, results/desk/scenarios.json |
| 8 | 2 | done | A case pauses for a fact and for approval, and resumes after a restart | results/desk/demo.json |
| 9 | 2 | not done | Skills load on demand and pass their evals | results/skills/evals.json |
| 10 | 2 | not done | Scenario set, red team and trajectory checks pass from recordings | results/desk/scenarios.json |
| 11 | 2 | done | Traces and cost per decision are recorded | results/traces/desk-demo.parquet, results/desk/demo.json |
| 12 | 2 | done | The workbench renders typed views; floor against desk is written; v0.2.0 | web/public/data/desk-session.json, results/bench/floor_vs_desk.json |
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

The full ledger, one row per capability, is in [RESULTS.md](RESULTS.md).

## What runs today

- **The schedule store.** Every revision of the tariff schedule from
  2024HTSBasic to 2026HTSRev24:
  69 releases, 113,316 line
  versions over 30,795 codes, readable as of any date. Each
  release reconciles with the row count of its source file, and
  0 rows were quarantined. Three known changes from the
  archive are pinned in tests.
- **The fetches.** The schedule and HSCodeComp are fetched by workflow into GitHub releases with a
  lock of digests, and a stopped run resumes. The ATLAS precedents wait on a Hugging Face token.
- **Track B, the transfer test.** HSCodeComp, 632 products, never trained on.
  346 of its 352 distinct labels are in force on the
  as of date, and 0 inputs name their own code. Schedule search alone,
  with no precedents and no model, gets the heading right for
  19.0% of products (15.8% to
  22.2%) and six digits for 9.5%
  (7.1% to 11.9%). For scale, the
  HSCodeComp paper reports 46.8% for its best system and
  95.0% for human experts (published, not rerun, and not scored at
  the same level as the figures above).
- **The floor service.** Product facts and a date in; ranked candidates out, each with the schedule
  lines from its heading down quoted exactly with the release that holds them, or a plain reason to
  abstain. Every answer is logged before it is returned. On the real store it is a weak control
  without precedents, and the evidence file shows a confident wrong answer among its three.
- **Tool servers.** The schedule and precedents servers pass conformance at protocol revision
  2026-07-28 over memory, stdio and streamable HTTP, with every parameter bounded twice.
- **The desk.** A graph from intake to record that pauses for a missing fact and for a person's
  approval, and resumes after a restart. A verifier in plain code refuses any quote, code or figure
  that no tool returned, and every red team stand in is stopped. The floor is its only reasoner until
  a provider key is set, so no decision from a model is claimed.
- **The duty engine.** Base duty and each added measure for a line, an origin and a date, every
  figure citing the line version it came from. A sweep over the 518 lines of
  the six families ran 12,390 times; what it cannot model is listed in
  [docs/not-modeled.md](docs/not-modeled.md).
- **The refund desk.** 18 refund rules as cited data, 11
  of them primary with 21 quotes checked against their source. The
  engine meets all 140 planted cases of the simulated importer and writes
  20 worked examples a person can check with a calculator.
  It builds a validated upload file and refuses every request to file, 20
  of 20 red team cases.
- **The watch.** It diffs each new release against the last and reprices the simulated catalog the
  day before and the day it starts. Replayed over the 25 releases in results/watch/replay.json,
  it flagged 46.3% of the line changes that touch a catalog product, and every
  flag was a real change (precision 100.0%). Nearly all of the misses are
  changes to a description or a footnote.
- **The study.** The plan was registered and hashed before any trade data was read, and each
  estimator recovered its planted answer on a simulator over 100
  replications. The questions themselves wait on the Census fetch.
- **The engagement.** 18 role play documents for the simulated
  importer, from discovery to a value estimate given as ranges, a memo and a readout deck, in
  [engagement](engagement).

## Five rules

- Real or not claimed. Every capability either ran and left an evidence file, or the ledger says
  local only or not built.
- As of a date. Every schedule line, duty figure and rule carries the date it is true for.
- No number from the model. Every figure in an answer comes from a tool result, and plain code
  checks it.
- The desk prepares. A person decides and files. Nothing here files, submits or sends anything to a
  customs system.
- No view on policy. The project measures and reports. It takes no position on trade policy.

## Architecture

The schedule store is the one place every agent reads the schedule from, as of a date. The desk, the
watch and the refund desk each prepare work for a person, and none of them files anything. A case
diagram and the life of a refund claim are in [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart LR
  subgraph sources[Public sources]
    hts[Tariff schedule releases]
    fr[Federal Register notices]
    comp[HSCodeComp]
    census[Census trade tables]
  end
  subgraph ingest[Ingest]
    fetch[packages/schedule fetch]
    wh[warehouse dbt models and tests]
  end
  store[(packages/schedule store)]
  subgraph tools[Tool servers]
    tsrv[packages/tools schedule server]
    psrv[packages/tools precedents server]
  end
  floor[packages/models floor]
  subgraph agents[Agents]
    desk[packages/desk graph]
    watch[packages/watch pipeline]
    refunds[packages/refunds desk]
  end
  duty[packages/duty engine]
  rules[(rules: refunds, scope, watch)]
  sim[(packages/sim simulated importer)]
  prov[packages/providers router and ledger]
  skills[skills folder, loaded by packages/skills]
  api[packages/api service]
  web[web workbench]
  study[packages/study]
  bench[packages/bench]
  trace[packages/tracing]
  hts --> fetch --> wh --> store
  comp --> bench
  fr --> watch
  census --> study
  store --> tsrv --> floor --> desk
  prec[(packages/precedents index)] --> psrv --> floor
  skills --> desk
  prov --> desk
  desk --> trace
  store --> duty
  rules --> duty
  rules --> refunds
  duty --> watch
  duty --> study
  sim --> refunds
  sim --> watch
  floor --> bench
  desk --> api --> web
  refunds --> web
  watch --> web
  study --> web
```

## Doors

One page per role, each naming three files to read first, the evidence behind them, and five
questions I should be able to answer about that part.

- [AI engineer](docs/doors/ai-engineer.md): the desk agent, its verifier and its bounded tools.
- [Machine learning engineer](docs/doors/machine-learning-engineer.md): the tracks, the label audit,
  the leakage tests and the metrics.
- [Data scientist](docs/doors/data-scientist.md): the registered study and its simulator.
- [Analytics engineer](docs/doors/analytics-engineer.md): the schedule store in dbt.
- [Forward deployed engineer](docs/doors/forward-deployed-engineer.md): the engagement with the
  simulated importer.
- [Software engineer](docs/doors/software-engineer.md): the typed service, the budget ledger and the
  gates.
- [Data analyst](docs/doors/data-analyst.md): the duty engine, the refund desk and the watch.
- [Business analyst](docs/doors/business-analyst.md): rules as cited data, the rollout and what was
  refused.

The [skills map](docs/skills-map.md) maps every capability in the plan to its code and its evidence.

## Run it on one machine

`make setup`, then `make demo`. It pulls the schedule store, builds the site against a local service
and serves both, with no account and no key; the desk reasons through the floor until a model key is
set. CI runs the same thing on every push and walks one case through the live desk to approval.
[docs/demo-script.md](docs/demo-script.md) is the script for the demo video.

## How it was built

I wrote the build plan in [docs/SPEC.md](docs/SPEC.md) and built it in sessions with Claude, an AI
coding assistant, working through the steps in order. Claude wrote most of the code under my name
and every commit carries a co author line that says so. What keeps that honest is checked, not
promised: the gates run on every commit, every number in this file is rendered from
results/manifest.json, and the ledger decides what may be claimed. [DECISIONS.md](DECISIONS.md) holds
the dated choices and reversals, and [docs/borrowed.md](docs/borrowed.md) lists every file or pattern
taken from elsewhere with its licence.

## Gates

Every commit runs seven gates: a scan for keys and passwords in every tracked file, no em dash or
en dash, a vocabulary list of marketing and loaded policy words, the statement on every surface, a
scan for identifiers that should not be published, the claim gate, which renders this file from the
manifest and fails on any difference, and the page number gate, which fails any number on a built
page that is not in the data.

```
make gates
make check
```

## Licence

Apache 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
