> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Practice

Seven exercises for me to do by hand, each with a checker. The checkers live in
[scripts/check_practice.py](../scripts/check_practice.py). My answers go in [answers](answers),
which is kept apart from the main code. Nothing in the main code solves an exercise for me.

Run one checker, or all of them:

```
uv run python scripts/check_practice.py fresh-set
uv run python scripts/check_practice.py all
```

A checker reads only the answer files and the stored schedule. It never fetches anything. Three of
them need the schedule store on disk, which `uv run python scripts/pull_release.py store` puts in
data/stores/schedule; without it they check the format and say what they skipped.

| Exercise | Checker name | Answer files |
| --- | --- | --- |
| [Collect a fresh set by hand](exercises/fresh-set.md) | fresh-set | answers/fresh-set/rulings.csv |
| [Classify ten products by hand](exercises/classify-by-hand.md) | classify-by-hand | answers/classify-by-hand/answers.csv, differences.md |
| [Write the as of query](exercises/as-of-query.md) | as-of-query | answers/as-of-query/as_of.sql, history.sql |
| [Add one runtime skill with its eval](exercises/add-a-skill.md) | add-a-skill | a new folder under skills and its eval |
| [Add one refund rule from a source](exercises/add-a-refund-rule.md) | add-a-refund-rule | a new rule in rules/refunds and its test |
| [Check five worked refund examples](exercises/worked-examples.md) | worked-examples | answers/worked-examples/checks.csv |
| [Reproduce one study estimate](exercises/study-estimate.md) | study-estimate | answers/study-estimate/notebook.ipynb, estimate.json |

Each exercise has an issue in the repository, assigned to me, that closes when its checker passes.
