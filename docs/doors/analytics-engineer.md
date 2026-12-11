> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Analytics engineer

The schedule store, built in dbt as one table of line versions, readable as of any date.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [warehouse/models/core/core_line_versions.sql](../../warehouse/models/core/core_line_versions.sql). The core model. A version opens when a line first appears or any field changes, and closes at the start of the release that changes or removes it.
- [warehouse/tests/assert_versions_do_not_run_backwards.sql](../../warehouse/tests/assert_versions_do_not_run_backwards.sql). A data test that fails when any version closes before it opens.
- [packages/schedule/src/tenthdigit_schedule/store.py](../../packages/schedule/src/tenthdigit_schedule/store.py). The store in Python, with the same rule for which version is in force on a day and which belongs to a release.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Schedule store: every release since 2024, as of any date | ran | results/schedule/store.json |
| As of lookups tested on three pinned known changes | ran | results/schedule/store.json |
| Schedule fetch with digest lock, resumed on a second run | ran | results/fetch/schedule.json |

## Five questions

- What is the difference between a version in force on a day and a version that belongs to a release?
- What happens when two releases start on the same day?
- How does each release reconcile with its source file, and where do bad rows go?
- Why is the fetch locked by digests, and how does a stopped run resume?
- How would you answer what the line for one code said on one date, with its history, in one query?

[All doors](../../README.md#doors)
