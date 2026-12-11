> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Add one refund rule from a source

Add one rule to rules/refunds/rules.yaml from a source you read yourself, with the source in
sources.json and the exact quote it rests on. A rule with no source does not load. Then add a test
under tests/refunds that names the new rule id and checks what it changes.

The checker loads the rule book, finds the rules that are not among the shipped ones, and passes when
each new rule loads and at least one test file names it.
