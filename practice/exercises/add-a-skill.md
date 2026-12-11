> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Add one runtime skill with its eval

Add one runtime skill to the desk: a new folder under skills with its SKILL.md and sources.json, and
its eval of ten cases in evals/skills. Follow the shape of the nine skills already there. Write every
case yourself from the schedule text, never from a model and never from a ruling.

The checker finds the skills that are not among the nine shipped ones and runs grounding and the rule
tier on each. It passes when at least one new skill passes both.
