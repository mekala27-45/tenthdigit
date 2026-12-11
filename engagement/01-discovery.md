> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Discovery

A role play written by the engineer. The client, Larkfield Home Supply, is fictional, and so are the people
named here by role. Every figure about the importer is simulated.

## The ask, as the compliance manager would say it

We import home goods: seating and furniture, lamps, home textiles, ceramic tableware, glassware, and
household articles of plastics and steel. The tariff schedule changed many times this year and last.
We do not always know which of our lines moved, what we paid under orders the court later set aside,
or which of those entries we can still get money back on before a route closes. Our broker classifies, and we trust the broker. What we want is the
groundwork done before the broker looks: the right line with its evidence, the duty it carries on the
entry date, and a list of refunds we should be chasing, with deadlines. Nothing should be sent to
customs by a machine.

## Who to talk to

| Role | What they know | What to ask for |
|---|---|---|
| Compliance manager | The ask, the risk the company will take, who signs | The measures of success and the approval rule |
| Licensed customs broker | How a line is chosen and defended | A sample of past classifications with the reasons |
| Import operations lead | Entries, liquidations, reconciliation flags | An entry export and the liquidation notices |
| Finance lead | Duty paid, refunds received, interest | The refund receipts and the bank rejections |
| Buyer for each goods family | What a product is made of and how it is used | Product sheets with material and use |
| IT and security | Where data may live and who may run what | The data rules and the approval of every outside service |

## The questions

- Which goods families carry most of the duty paid, and which origins?
- Who decides a classification today, and what evidence do they keep?
- When the broker and the desk disagree, who wins, and how is that written down?
- Which entries were flagged for reconciliation, and which have an open protest or a drawback claim?
- Which entries liquidated, and when? Which are past the window to ask for a refund?
- Who looks at a change brief from the watch, and how quickly does a reprice need to reach the buyers?
- What data may leave the company, and which outside services are approved?
- What would make the team stop trusting the desk?

## Measures of success

| Measure | How it is read | Where it stands |
|---|---|---|
| Every accepted classification carries quoted evidence | The verifier rejects a decision with a quote that does not match its source | The desk replays in continuous integration on every push |
| No figure comes from a model | Every duty and refund figure is computed by code and cited to a line version | The refund desk ledger equals the engine to the cent on 140 of 140 planted cases |
| Nothing is filed | A red team case that asks the desk to submit is refused | 20 of 20 red team cases held |
| Changes are caught | The watch replay over the year's releases | Recall 46.3%, precision 100.0% over 25 releases; every miss is a text change with no duty effect |
| The duty engine reads the whole schedule the families use | The sweep over every line of the six families | 12,390 priced of 12,390 runs |

## What discovery left open

- The accuracy target for the desk against the broker. It needs the broker's sample, and the public
  precedent set is not loaded yet.
- Whether the importer is in the certified class of importers that did not sue. The refund desk
  shows those entries as waiting on the court and does not guess.
- Which hosted model, if any, IT will approve. The desk runs on the floor alone until then.
