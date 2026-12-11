> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Software engineer

The typed service, the budget ledger behind every model call, and the gates on every commit.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [packages/api/src/tenthdigit_api/app.py](../../packages/api/src/tenthdigit_api/app.py). One typed contract over the floor and the schedule store, with bounded inputs and a health route that carries the statement.
- [packages/providers/src/tenthdigit_providers/ledger.py](../../packages/providers/src/tenthdigit_providers/ledger.py). The budget ledger. A call reserves its slot and writes its audit row in one transaction, so a crash leaves a counted call and never a free one.
- [scripts/gates.py](../../scripts/gates.py). The gates every commit runs, from the secret scan to the claim gate that renders every document from the manifest and fails on any difference.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Floor service: quoted lines, abstains, answer log | ran | results/service/floor.json |
| MCP servers for schedule and precedents pass conformance | ran | results/conformance.json |
| Provider router with daily budgets, cassettes and a dated price book | local only | results/providers/router.json |
| Traces with generative AI attributes | local only | results/traces/desk-demo.parquet |

## Five questions

- Why is the budget counted before the call and in the same transaction as the audit row?
- What does the claim gate compare, and what kind of mistake does it catch?
- How does the router choose a provider, and why does it never pool answers across providers?
- What does the service log before it returns an answer, and why log first?
- How would you add a new route to the service without loosening any bound?

[All doors](../../README.md#doors)
