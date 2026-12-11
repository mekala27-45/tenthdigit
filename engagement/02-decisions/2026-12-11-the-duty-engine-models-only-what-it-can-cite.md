> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# 2026-12-11 The duty engine models only what it can cite

A role play written by the engineer for a fictional client, Larkfield Home Supply.

## Context

The buyers want a landed duty for every product. The schedule holds the general rate, the additional
measures a footnote points to, and country wide measures whose line text names the origin. Much else
that decides a real duty lives outside it: special programs, quotas, exclusions, valuation and origin
rules.

## Options

- A full duty calculator, with the parts outside the schedule filled in by hand.
- An engine that models only what it can cite from the stored schedule, and says plainly what it
   leaves out.

## Decision

The second option. Every figure cites a line version. A measure whose scope a note sets is left open and
marked as depending on facts, not guessed. The sweep over the six families ran
12,390 times and priced 12,390; the rest are counted by
reason. docs/not-modeled.md lists what the engine leaves out.

## Risk

A buyer may read an open measure as zero. The engine reports open measures beside the total, and the
watch brief names a change it cannot price instead of giving it a dollar figure.
