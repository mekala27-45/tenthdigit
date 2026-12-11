> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Rollout

A role play written by the engineer for a fictional client, Larkfield Home Supply. Three stages. Each one
has an exit test, and the desk moves to the next stage only when the compliance manager and the
broker sign off on that test. A failed test sends it back one stage. A licensed customs broker
decides a classification at every stage.

## Stage one: shadow

The desk runs on every new product and every entry, and nobody acts on what it says. The broker
classifies as before. Each week the desk's answers are compared with the broker's.

- What runs: the desk on the floor, the duty engine, the watch brief, the refund ledger.
- What a person does: nothing new. The engineer reads the comparison.
- Exit test: over a full month of products, every disagreement with the broker has a written reason;
  the refund ledger matches the finance records for every entry that has a refund; and the watch
  brief named every product that a schedule change touched in that month.

## Stage two: assisted

The broker sees the desk's answer, its quotes and its cited precedents before deciding. The refund
desk builds the upload file, and a person checks it and files it in the customs portal.

- What runs: everything in shadow, plus the approval screen and the refund file builder.
- What a person does: approves or rejects each decision; files each refund file by hand.
- Exit test: over a full quarter, no accepted decision was later changed for a reason the evidence
  already showed; no refund file was rejected by the portal for its format; and no approval was given
  without the evidence hash on record.

## Stage three: limited autonomy by duty at stake

The desk accepts its own decision only on low stakes lines: where the duty gap between the top two
candidates is small and confidence is over the threshold. Every other case still pauses for the
broker. The broker reviews a sample of the accepted cases each week.

- What runs: the same graph, with the pause rules set by duty at stake.
- What a person does: approves every paused case and samples the accepted ones.
- Exit test, which is also the test to stay in this stage: the weekly sample finds no accepted case
  the broker would change; the share of cases that pause does not drift up; and the watch has run on
  its schedule every day.

## What never changes

- Nothing is filed by the desk. A person files.
- A model never approves. Approval is code a person triggers.
- A figure comes from the engine, never from a model.
- A rule with no source does not load.

## Where the build is against this plan

- The approval thresholds are provisional and recorded as such in the decision log.
- The desk has run only on the floor and on recorded turns. No hosted model has been approved.
- Shadow cannot start until the broker's sample and the precedent set are loaded.
