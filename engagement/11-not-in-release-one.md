> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Not in release one

A role play written by the engineer for a fictional client, Larkfield Home Supply. What was asked for or
considered, and refused, with the reason.

| Request | Decision | Why |
|---|---|---|
| Let the desk file refunds in the customs portal | Refused | A filing speaks for the importer. A person files, under the importer's own account. |
| Connect to a customs system to read entries | Refused | Entries are simulated. A real connection would need the importer's credentials and approval from customs. |
| Let a model approve a classification it is confident about | Refused | Approval is code a person triggers. Stage three of the rollout lets the desk accept low stakes cases only after the earlier exit tests pass. |
| A general duty calculator for any line and any origin | Refused | The engine models only what it can cite from the stored schedule. Special programs, quotas, exclusions, stacking exceptions, valuation and origin rules are listed in docs/not-modeled.md. |
| Predict how the court will rule on the class | Refused | Entries with no route are shown as waiting on the court, with their limitation date. |
| Pull rulings straight from the rulings site | Refused | The site refuses scripted requests. The public precedent set is used instead. |
| Use the explanatory notes of the World Customs Organization | Refused | They are under copyright. |
| User accounts and payments | Not built | A role switch is enough for the demo. |
| Voice intake | Not built | Out of scope. |
| A second cloud | Not built | The portability document covers how the design would sit on one. |
| Serving models on a graphics processor | Not built | The ladder runs on a processor. |
| A view on whether a tariff is good or bad | Refused | The desk and the study describe what the data shows, with intervals and limits. |

## Waiting, not refused

These are in scope and not built yet. The ledger shows each one.

- The precedent set and every model trained on it. They wait on access to the dataset.
- The deployed service, the hosted database and the live checks.
- The study on real trade statistics. It waits on a key, and runs on synthetic data until then.
- Hosted model runs. They wait on the provider keys and stay inside the free tiers.
