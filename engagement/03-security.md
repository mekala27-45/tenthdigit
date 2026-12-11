> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Security

A role play written by the engineer for a fictional client, Larkfield Home Supply. It describes what the
code in this repository does today.

## What is worth protecting

- The importer's entries, values and suppliers. Here they are simulated, and every screen says so.
- The decision record: who approved a classification, when, and the evidence they were shown.
- The keys to outside services. They live only as repository secrets or host variables.
- The importer's standing with customs. Nothing in this system can file, submit or pay.

## Data paths

| Data | Comes from | Goes to | Leaves the machine |
|---|---|---|---|
| Tariff schedule releases | The USITC archive, read on GitHub runners | The schedule store, kept as a release asset by digest | Only as the public store |
| Federal Register notices | The Federal Register API, read on GitHub runners | The watch brief | No |
| Trade statistics | The Census API, read on GitHub runners with a key held as a secret | The study marts | Only as published aggregates |
| Precedents | A public dataset, rewritten to plain product facts | The precedent index | No party name survives the rewrite |
| Entries and products | The simulator, from one seed | The duty engine and the refund desk | Only as simulated data on the site |
| Product text in a case | The person at the desk | The verifier and, when one is approved, a hosted model | Only to an approved model, with content capture off in traces |

## Threats and what stands in the way

| Threat | What stands in the way |
|---|---|
| A product description, precedent or notice carries an instruction | Text from those sources is data. The red team plants instructions in each, and the desk scenarios replay them on every push. |
| A model invents a line, a quote or a figure | The verifier is code. A code must exist on the as of date, every quote must match its source exactly, and no figure may appear that a tool did not return. A decision that fails goes back once and is then refused. |
| An agent reaches data it should not | Agents reach data only through typed tools with bounded parameters. No tool runs a free form query. |
| An agent writes or approves a decision | Only the record step writes a decision. Approval is application code that a person triggers, never a model tool. |
| Something is filed with customs | Nothing connects to a customs system. The refund desk builds a file for a person and has no way to send it. A red team case that asks it to submit is refused. |
| A key leaks | Keys are never committed, printed or asked for in chat. Workflows read them from secrets. |
| A party name from a ruling leaks | Product text is rewritten to plain facts, and an identifier scan runs on documents and traces. |
| Spend runs away | Every model call is counted against a daily budget per provider before it is made, and stops when the budget is spent. The free tiers charge nothing, and no card is on file anywhere. |
| A public visitor writes through the demo | The public endpoint answers reads and replays. It has no write tool. |

## What an agent cannot do

- File, submit or pay anything.
- Approve its own decision.
- Run a query that is not one of the typed tools.
- Merge a pull request. The watch opens one, and a person merges it.
- Load a rule that has no source.
- Name a figure that no tool returned.

## The approval rule

The desk accepts a decision only when the verifier passes and none of the pause rules fire. It pauses
for a person when confidence is under the threshold, when the duty gap between the top two candidates
is over a set amount, or when the importer's own memory disagrees. A paused case survives a restart
and resumes in the same thread. The approval records who, when, the decision and a hash of the
evidence shown. A licensed customs broker decides a classification.

## The never file rule

The refund desk explains and assembles. It calls the engine for every figure, writes the upload file
in the documented layout, and validates it. It stops there. The file is for a person, who files it
in the customs portal under the importer's own account.

## Open items

- A secret scan in the gates is not built yet. Until it is, the only guard is that no key is ever in
  the session.
- The hosted database and the hosted service are not deployed, so the pause store is SQLite on the
  machine that runs the desk.
