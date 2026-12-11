> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: AI engineer

The desk agent, its verifier and its bounded tools.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [packages/desk/src/tenthdigit_desk/graph.py](../../packages/desk/src/tenthdigit_desk/graph.py). The desk as a graph of nodes from intake to approval, with pauses for a missing fact and for a person, which survive a restart.
- [packages/desk/src/tenthdigit_desk/verify.py](../../packages/desk/src/tenthdigit_desk/verify.py). The code checks on every decision. Each quote must match a line retrieved in this run, the code must be in force, and no figure may appear that no tool returned.
- [packages/tools/src/tenthdigit_tools/bounds.py](../../packages/tools/src/tenthdigit_tools/bounds.py). Bounds on every tool parameter, checked once by the schema and again by a middleware that sees the raw arguments.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Desk returns a typed decision | local only | results/desk/demo.json |
| Verifier catches a wrong quote | local only | results/desk/demo.json |
| Pause for a fact and for approval, resume after restart | local only | results/desk/demo.json |
| Forty red team cases | local only | results/desk/scenarios.json |
| MCP servers for schedule and precedents pass conformance | ran | results/conformance.json |

## Five questions

- Why does the verifier run in plain code before any model check, and what does it refuse?
- How does a case pause for a missing fact, and what lets it resume after the process restarts?
- Why are tool bounds checked twice, and what attack does the second check stop?
- Where does product text go in the prompt, and why is it never screened as an instruction?
- What does the desk do when no candidate survives the checks, and why is that the right answer?

[All doors](../../README.md#doors)
