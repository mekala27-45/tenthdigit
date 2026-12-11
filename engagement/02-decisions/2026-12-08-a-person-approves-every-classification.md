> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# 2026-12-08 A person approves every classification

A role play written by the engineer for a fictional client, Larkfield Home Supply.

## Context

The compliance manager wants the groundwork done before the broker looks, and does not want a
machine speaking for the company. A classification decides the duty paid and can be challenged by
customs years later.

## Options

- The desk decides, and the broker samples afterwards.
- The desk proposes with quoted evidence, and a person approves every decision.
- The desk only searches, and the broker does the rest by hand.

## Decision

The second option. The desk proposes one typed decision with quoted schedule lines, cited precedents, the
facts it relied on and the facts it lacked. Approval is application code a person triggers, and it
records who, when, the decision and a hash of the evidence shown. A licensed customs broker decides a
classification.

## Risk

The broker may approve without reading. The pause rules send the hard cases to the broker with the
reason they paused, and the rollout's assisted stage checks that no approval was given without the
evidence hash on record.
