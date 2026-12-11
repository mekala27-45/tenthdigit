> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Machine learning engineer

The benchmark tracks, the label audit, the leakage tests and the metrics with intervals.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [packages/bench/src/tenthdigit_bench/leakage.py](../../packages/bench/src/tenthdigit_bench/leakage.py). The leakage tests. An input that names its own code is stripped and counted, exact overlap across the split fails, and near duplicates are reported.
- [packages/bench/src/tenthdigit_bench/audit.py](../../packages/bench/src/tenthdigit_bench/audit.py). The label audit. Every label is checked against the releases it exists in, and accuracy is reported on all labels and on labels in force on the as of date.
- [packages/bench/src/tenthdigit_bench/metrics.py](../../packages/bench/src/tenthdigit_bench/metrics.py). Exact match at each level of the code, top k at the heading, a hierarchy distance and selective accuracy, each with a bootstrap interval from a fixed seed.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Label audit against the schedule, Track B | ran | results/bench/track_b.json |
| Leakage check on Track B: inputs naming their own code | ran | results/bench/track_b.json |
| Schedule search baseline on Track B at four and six digits | ran | results/bench/track_b.json |
| Floor against desk on the test rows | ran | results/bench/floor_vs_desk.json |

## Five questions

- Why report accuracy twice, on all labels and on labels in force today?
- How can a product description leak its own label, and what does the pipeline do about it?
- Why does every figure on a small test set carry a bootstrap interval, and what does the interval not cover?
- Why is the transfer set never trained on, and what would change if it were?
- What is selective accuracy, and how would you pick the abstain threshold without touching the test rows?

[All doors](../../README.md#doors)
