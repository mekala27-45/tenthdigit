> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Data analyst

The duty engine, the refund desk and the watch, each giving dollars a person can check line by line.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [packages/duty/src/tenthdigit_duty/engine.py](../../packages/duty/src/tenthdigit_duty/engine.py). The duty for one line, origin, date and value, with the base duty and each added measure citing the line version it came from.
- [packages/refunds/src/tenthdigit_refunds/desk.py](../../packages/refunds/src/tenthdigit_refunds/desk.py). The refund desk. A fixed set of plain questions about the book of entries as of a day, each answer naming the rules it rests on.
- [packages/watch/src/tenthdigit_watch/pipeline.py](../../packages/watch/src/tenthdigit_watch/pipeline.py). One watch run over a pair of releases. It prices the catalog the day before and the day of, and briefs only what moved.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Duty engine citing a line for every figure | ran | results/duty/sweep.json |
| Refund engine matches worked examples | ran | results/refunds/eval.json |
| Refund rules as cited data | ran | rules/refunds/sources.json |
| Watch replay over the 2026 releases | ran | results/watch/replay.json |

## Five questions

- Why does the watch price the catalog on the day before and the day a release starts?
- Which measures does the duty engine leave out, and where is that list?
- How do you check one refund figure by hand from the entry lines and the published interest rates?
- What does at risk mean for an entry, and which date decides it?
- How would you explain a refund shortfall to the importer in two sentences?

[All doors](../../README.md#doors)
