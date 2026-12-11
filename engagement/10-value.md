> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Value

A role play written by the engineer. Simulated data. Larkfield Home Supply is fictional. Every figure below is computed by scripts/engagement_value.py from the simulated book, and every assumption
is listed at the end. The figures are ranges where the answer depends on something not yet known.

## The book

The simulated importer has 480 entries with
1,210 lines, worth $94,821,807. It deposited
$14,995,920 in duty, of which $5,816,456 was under the
orders the court set aside.

## Refunds at stake

On the day the first refund route opened, 137 entries were
open on it, worth $5,275,612 in refundable duty.
$937,646 of that sat on 22 entries
whose route closed within 60 days. This is the list a person
needed in the first week.

On the evaluation day a refund is on record for 139 entries, and
$5,193,207 was received. Reconciliation against what the engine expected
finds:

| Outcome | Entries |
|---|---|
| Paid in full | 123 |
| Short | 7 |
| Missing interest | 6 |
| Payment rejected by the bank | 3 |

The shortfall across those entries is $119,042.
6 more entries wait on the court, with
$76,332 of refundable duty and
$8,185 of estimated interest.

**Still to recover: $119,042 to $203,559.** The low
end is the shortfall alone. The high end adds every entry that waits on the court, in full.

## Misclassification exposure

Each of the 1,210 priced entry lines was priced again on every other
line under the same six digit subheading in force on its entry date, with the same origin, value and
facts. On the declared lines this reading gives $14,995,920 of duty, the same
as the simulator deposited, so the method reads the book as it was built.

- **Up to $1,659,522 more** if every line had been moved to the dearest line in
  its subheading. This is what a reclassification by customs could add before any penalty.
- **Up to $984,511 less** if every line had been moved to the cheapest line in
  its subheading. This is the most the importer could have overpaid if its lines were wrong the
  other way.

1,184 lines had at least one sibling with a figure; the other
26 are the only line in their subheading. Neither end is a forecast: it is the size of the question a broker answers line by
line, and it is why the desk pauses when the duty gap between its top two candidates is large.

## Assumptions

- The importer, its products, entries, refunds and payments are simulated from one seed.
- The importer did not sue, so the third refund route is not open to it.
- The shortfall on entries with a refund on record can be recovered by following up with customs.
- The court's ruling on entries that wait on it is not guessed: they count as nothing at the low end and in full, with estimated interest, at the high end.
- A misclassification stays inside the six digit subheading of the declared line.
- Only the base rate and the measures the engine applies are counted, as the simulator deposits them: a measure that depends on facts is left out, and so is a measure under the orders the court set aside once collection ended.
- No penalty or interest on underpaid duty is added to the exposure.
