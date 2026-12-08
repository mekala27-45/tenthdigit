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

1 of the 29 items in the definition of done are done.
The ledger holds 51 capabilities: 4 ran in a
workflow, 0 ran locally only, and 47
are not built yet. A capability counts as ran only when a GitHub Actions run left its evidence file.

| Item | Phase | Status | What | Evidence |
|---:|---:|---|---|---|
| 1 | 1 | done | Every release since 2024 is stored; an as of lookup is tested on three known changes | results/schedule/store.json, results/schedule/store.json |
| 2 | 1 | not done | Three tracks defined; label audit and leakage tests pass | none yet |
| 3 | 1 | not done | Baselines scored with intervals beside the published numbers | none yet |
| 4 | 1 | not done | The floor answers with quoted lines and precedents, and abstains | none yet |
| 5 | 1 | not done | Tool servers pass conformance | none yet |
| 6 | 1 | not done | Service and shell are live; verify-live wrote evidence; v0.1.0 | none yet |
| 7 | 2 | not done | The desk returns a typed decision; the verifier catches a wrong quote | none yet |
| 8 | 2 | not done | A case pauses for a fact and for approval, and resumes after a restart | none yet |
| 9 | 2 | not done | Skills load on demand and pass their evals | none yet |
| 10 | 2 | not done | Scenario set, red team and trajectory checks pass from recordings | none yet |
| 11 | 2 | not done | Traces and cost per decision are recorded | none yet |
| 12 | 2 | not done | The workbench renders typed views; floor against desk is written; v0.2.0 | none yet |
| 13 | 3 | not done | A free GPU job trained the retriever and the heading model | none yet |
| 14 | 3 | not done | The small language model ran quantized on a processor | none yet |
| 15 | 3 | not done | Calibration, the abstain threshold and its interior test | none yet |
| 16 | 3 | not done | The ladder and the cascade tables; the default changed or stayed, with the reason | none yet |
| 17 | 3 | not done | Error analysis from 100 read errors; model cards; transfer test; v0.3.0 | none yet |
| 18 | 4 | not done | The duty engine cites a line for every figure; not modeled list | none yet |
| 19 | 4 | not done | Simulated catalog and entries with planted cases | none yet |
| 20 | 4 | not done | Refund rules load only with sources; the engine matches the worked examples | none yet |
| 21 | 4 | not done | The upload file validates; the agent refuses to submit | none yet |
| 22 | 4 | not done | The watch job ran on a schedule and opened a real pull request | none yet |
| 23 | 4 | not done | Replay scores on the 2026 releases; v0.4.0 | none yet |
| 24 | 5 | not done | The plan hash predates the analysis; each estimator passed its simulator | none yet |
| 25 | 5 | not done | Three questions answered in neutral words with intervals | none yet |
| 26 | 5 | not done | Study page, notebooks and workbook | none yet |
| 27 | 5 | not done | Engagement documents, memo, diagrams, doors, skills map | none yet |
| 28 | 5 | not done | Practice folder ready; demo video linked | none yet |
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

## Five rules

- Real or not claimed. Every capability either ran and left an evidence file, or the ledger says
  local only or not built.
- As of a date. Every schedule line, duty figure and rule carries the date it is true for.
- No number from the model. Every figure in an answer comes from a tool result, and plain code
  checks it.
- The desk prepares. A person decides and files. Nothing here files, submits or sends anything to a
  customs system.
- No view on policy. The project measures and reports. It takes no position on trade policy.

## How it was built

I wrote the build plan in [docs/SPEC.md](docs/SPEC.md) and built it in sessions with Claude, an AI
coding assistant, working through the steps in order. Claude wrote most of the code under my name
and every commit carries a co author line that says so. What keeps that honest is checked, not
promised: the gates run on every commit, every number in this file is rendered from
results/manifest.json, and the ledger decides what may be claimed. [DECISIONS.md](DECISIONS.md) holds
the dated choices and reversals, and [docs/borrowed.md](docs/borrowed.md) lists every file or pattern
taken from elsewhere with its licence.

## Gates

Every commit runs five gates: no em dash or en dash, a vocabulary list of marketing and loaded policy
words, the statement on every surface, a scan for identifiers that should not be published, and the
claim gate, which renders this file from the manifest and fails on any difference.

```
make gates
make check
```

## Licence

Apache 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
