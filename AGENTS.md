# Rules for any coding agent working here

Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or
legal advice. A licensed customs broker decides a classification. No employer data, code or name is
used here.

Read docs/SPEC.md first, then BUILD_STATE.md for where the build stands. Work the steps in order.

## The five rules

1. Real or not claimed. A capability either ran and left an evidence file, or evidence/ledger.yaml
   says local only or not built.
2. As of a date. Every schedule line, duty figure and rule carries the date it is true for. Never
   price with a schedule from another day.
3. No number from the model. Every figure in an answer comes from a tool result and plain code
   checks it.
4. The desk prepares. A person decides and files. Nothing here files, submits or sends anything to a
   customs system.
5. No view on policy. Describe what the data shows, with intervals and limits.

## Hard lines

- Never commit a key, print a key, or ask for one in chat. Keys live in repository secrets.
- Never scrape rulings.cbp.gov. It refuses scripted access and that is respected.
- Never use the explanatory notes of the World Customs Organization. They are copyrighted.
- No company, brand or person name from a ruling appears anywhere. Rewrite to plain product facts.
- The importer is fictional: Larkfield Home Supply. Simulated data is labeled simulated.
- A legal or process rule lives in rules/ with its source, date read, effective dates and
  verification level. A rule with no source does not load.
- Agents reach data only through typed tools with bounded parameters.
- No stubs, no TODO comments, no claim the ledger does not hold.

## Before every commit

```
make check
```

That runs ruff, mypy strict, pytest and the six gates: dashes, vocabulary, statement, identifiers,
claims, page numbers. `make hooks` installs the gates as a pre-commit hook.

## Style

Plain typed Python with names from the domain: heading, line, release, entry, liquidation, route,
precedent. Comments only where the reason is not obvious. SQL is one statement per file with a header
and uppercase keywords. Tests are named for the behavior they pin. Commit subjects are short,
imperative and lower case. Commits are authored as Ajay Mekala and keep the co author line.

## Where things run

Data fetching, live model calls, training, deploys and live checks run in GitHub Actions workflows
that hold the secrets. Local runs and CI replay recordings. Do not depend on the session reaching an
outside host.
