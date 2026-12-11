> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# What the duty engine does not model

The duty engine in packages/duty reads the stored schedule and nothing else. Every figure it returns
cites the line version it came from. What it cannot cite from the schedule it leaves out, and every
result repeats this list in its not_modeled field.

## In scope

- The general rate of the line, or of the nearest line above a statistical suffix that carries one.
  Free, ad valorem, specific and compound rates the rate parser reads. A specific rate needs the
  quantity in the unit the rate names. A rate the parser does not read gives no figure.
- Chapter 99 lines in force on the entry date whose text names the origin, or any country, with a
  rate the parser reads. Such a measure is applied in full, ad valorem on the customs value, when no
  note sets its scope, or when a footnote in the general column of the line points to it.
- Exceptions written in the line text. A measure is not applied when it excepts a heading that
  applies to the same goods. A measure is left open when it excepts a heading that is itself open,
  or an exemption that names the origin and is defined only by a note.

## Open, reported as depends and kept out of the total

- A measure whose scope is set in a chapter 99 note, such as a subdivision of U.S. note 2 or a list
  of subheadings in U.S. note 20. The store does not hold the chapter 99 notes yet.
- Depends amounts are listed one by one and never summed, because some of them exclude others.

## Not modeled

- Special program rates in the special column.
- Column 2 rates for the countries general note 3(b) names.
- Measures on named goods, such as steel, aluminum, copper, lumber and vehicles, whose lines name
  the goods rather than articles of an origin.
- Quotas and their in quota and over quota rates.
- Exclusions granted by notice outside the line text. Where a footnote settles that a measure
  covers the line, exclusions stay a written assumption on the measure.
- Stacking rules outside the line text.
- Valuation, origin rules, and merchandise processing and harbor fees.
- Origins named as a group, such as the European Union. The engine matches an origin by name and
  does not hold a member list.
- Court rulings and agency notices that stop collection of a measure the schedule still lists. The
  engine reads such a measure as the schedule states it, and the reading field of every result
  says so. The refund rules in rules/refunds/ are where such rulings are cited.
