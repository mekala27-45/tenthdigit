> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Door: Data scientist

The registered study of what the tariff changes did to trade, and the simulator that tests each estimator first.

This page is a way in for a reader in this role. It names three files to read first, the evidence
behind that part, and five questions I should be able to answer about it without notes.

## Three files to read

- [packages/study/src/tenthdigit_study/plan.py](../../packages/study/src/tenthdigit_study/plan.py). The registered plan and its digest. A later change to the plan must come with a dated deviation that names the new digest.
- [packages/study/src/tenthdigit_study/estimators.py](../../packages/study/src/tenthdigit_study/estimators.py). The three estimators. A value weighted rate gap, an event study with a pre trend test and a placebo, and a shift share split with a jackknife interval.
- [packages/study/src/tenthdigit_study/simulate.py](../../packages/study/src/tenthdigit_study/simulate.py). Simulated data with a known answer for each estimator, so each one is proven before it sees real trade data.

## Evidence

A capability counts as ran only when a workflow run left its evidence file. The status comes from
[evidence/ledger.yaml](../../evidence/ledger.yaml).

| Capability | Status | Evidence file |
| --- | --- | --- |
| Registered study plan with hash | ran | results/study/plan.json |
| Each estimator proven on a simulator | ran | results/study/simulator.json |
| Three study questions answered with intervals | not built | none yet |
| Study page, notebooks and workbook | local only | kaggle/study/q1_effective_and_statutory.ipynb |

## Five questions

- Why is the plan hashed and stored before any real data is read?
- What does the placebo in the event study test, and what would a failed pre trend test mean?
- Why split a change in an origin share into a within part and a between part?
- How does the simulator show that an estimator recovers a known effect, and what can it not show?
- How do you report an estimate in neutral words, without a view on whether the tariff was good or bad?

[All doors](../../README.md#doors)
