> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Forward deployed engineer

The engagement with the simulated importer, from discovery to the value estimate and the rollout.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [engagement/01-discovery.md](../../engagement/01-discovery.md). The ask as the compliance manager would say it, who to talk to, the questions, and the measures of success.
- [engagement/10-value.md](../../engagement/10-value.md). Refunds at stake and misclassification exposure for the simulated importer, as ranges, with every assumption stated.
- [scripts/engagement_value.py](../../scripts/engagement_value.py). The value estimate as a script that reads the simulated book with the same engines the desk uses, and fails when declared duty does not equal what was deposited.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Engagement documents, memo and deck | ran | engagement/memo.md |
| Simulated catalog, entries and planted cases | ran | data/sim/summary.json |
| Upload file builder validates | ran | results/refunds/desk.json |
| Refund agent refuses to submit | ran | results/refunds/desk.json |

## Five questions

- What did discovery leave open, and who would you ask next?
- Why is the value given as a range, and what moves it from the low end to the high end?
- What would make the importer move from the shadow stage to the assisted stage?
- Why does the desk never file, and how is that enforced in code rather than in a prompt?
- How would the same design sit on a cloud platform the client already runs?

[All doors](../../README.md#doors)
