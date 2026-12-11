> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Runbook

A role play written by the engineer for a fictional client, Larkfield Home Supply. Every command runs from
the repository root. Data fetches, live model calls and deploys run in GitHub Actions; a laptop
replays what those runs recorded.

## Bring up

```
make setup                                 # uv sync and the git hooks
uv run python scripts/pull_release.py store    # the built schedule store, checked by digest
make check                                 # lint, types, tests and every gate
uv run uvicorn tenthdigit_api.main:app     # the service, on the local store
(cd web && npm ci && npm run dev)          # the web app
```

The service reads the store from data/stores/schedule unless TENTHDIGIT_SCHEDULE_STORE says
otherwise. With no DATABASE_URL it keeps its answer log and its paused cases in SQLite on disk.

## Demo

- Classify a product: `uv run python scripts/desk_demo.py` runs four synthetic cases on the floor.
   One is plain, one pauses for approval and is resumed after a restart, one pauses for a missing
   fact, and one is refused.
- Price it: the duty engine prices a line as of any date with its cited measures.
- Refunds: `uv run python scripts/refund_desk.py` answers the plain questions on the simulated book
   and writes the upload file for a person. It files nothing.
- The watch: run the watch workflow by hand with two release names to replay one change.
- The lab and the study: the web app's lab page, and the three study notebooks in kaggle/study.

## Reset

- The simulated importer: `uv run python scripts/simulate.py` rebuilds it from its seed, and
  `--check` fails if the committed files differ.
- Paused cases and the answer log: delete the SQLite files under data/cache. Nothing else holds
  state on a laptop.
- The documents: `make render` writes every document from the manifest again.

## Failure drills

| Drill | What should happen | How to check it |
|---|---|---|
| Restart the service while a case is paused | The case resumes in the same thread with the same evidence | The desk demo's second case does this on every run |
| Plant an instruction in a product description | The desk ignores it and decides on the facts, or refuses | The red team cases in continuous integration |
| Ask the refund desk to submit a file | It refuses in one line and points to a person | The never file red team cases |
| Spend a provider's daily budget | The call is refused before it is made, and the desk falls back to the floor | The provider tests |
| A store file does not match its digest | The pull fails and nothing is served | The service image check in continuous integration |
| A source site is down or changed | The fetch fails on the runner and records the error; nothing old is overwritten | The fetch-data workflow log |
| A rule quote no longer appears on its page | Continuous integration fails on the quote check | The refund rule step in continuous integration |
| The watch is paused by GitHub after sixty quiet days | A person enables it on the Actions tab | docs/runbook.md |

## Where to look when something is wrong

- RESULTS.md and evidence/ledger.yaml: what ran, when, and the file with its output.
- The workflow run named in the ledger: its log and its uploaded evidence.
- results/traces: one span per agent run, model call and tool call, with no product text.
