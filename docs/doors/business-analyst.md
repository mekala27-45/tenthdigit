> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Business analyst

Rules as cited data, the rollout by stage, and what was refused for the first release.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [rules/refunds/rules.yaml](../../rules/refunds/rules.yaml). Every refund rule as data, each tied to a source. A rule with no source does not load.
- [engagement/04-rollout.md](../../engagement/04-rollout.md). The shadow, assisted and limited autonomy stages, each with a test that must pass before the next one starts.
- [engagement/11-not-in-release-one.md](../../engagement/11-not-in-release-one.md). What was refused for the first release and why, and what is waiting rather than refused.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Refund rules as cited data | ran | rules/refunds/sources.json |
| Refund agent refuses to submit | ran | results/refunds/desk.json |
| Engagement documents, memo and deck | ran | engagement/memo.md |

## Five questions

- Why keep rules as cited data instead of in code?
- What is the exit test for the shadow stage, and who signs it off?
- Which requests does the desk refuse outright, and what does it say instead?
- How would you change a rule when the agency publishes new guidance?
- What would you need from the importer before the limited autonomy stage?

[All doors](../../README.md#doors)
