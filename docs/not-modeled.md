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
- Measures with a scope rule in rules/scope/. A rule quotes the chapter 99 note word for word and
  states in plain fields the origins, the rate, the headings whose goods it leaves out, and any entry
  window or end. CI checks each quote against the chapter 99 PDF of the release the rules were read
  from, and a rule whose quote is not found does not load. The rules today cover the fentanyl
  measures on Mexico, Canada and China in U.S. note 2 and the end of the Section 122 surcharge.
  Each fact exemption the note names, such as donations or USMCA goods, is an assumption on the
  measure unless the request states the fact. A goods line on a list exemption, such as the wood
  lists of U.S. note 37, leaves the measure open.
- Exceptions written in the line text. A measure is not applied when it excepts a heading that
  applies to the same goods. A measure is left open when it excepts a heading that is itself open,
  or an exemption that names the origin and is defined only by a note.

## Open, reported as depends and kept out of the total

- A measure whose scope is set in a chapter 99 note and has no scope rule yet, such as the
  reciprocal lines in U.S. note 2(v) and the Section 301 lists in U.S. note 20 where no footnote on
  the goods line settles them. The chapter 99 notes are fetched as their own release; each rule is
  read by hand and quoted, because the notes chain lists across subdivisions.
- A measure whose rule names a window of entry dates the engine cannot place, such as an earlier
  text of the note than the release the rule was read from.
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

## The simulated importer

- The importer pays the base duty and every measure the duty engine applies. A measure the engine
  leaves open is listed on the entry line with its amount and is not deposited.

## The refund engine

- The deposit date. Interest runs from the entry date, which stands in for the deposit date the
  entry record does not hold, so the estimate runs a few days long.
- The lower rate on the part of a corporate overpayment above 10,000 dollars, and interest past the
  last quarter the cited notice prints. Past that quarter the engine gives no interest figure.
- Entries flagged for reconciliation with the reconciliation entry already filed. CBP says a future
  phase will take them; until a message says how, the engine rejects them with that rule id.
- How the court will rule. An entry no phase takes is shown as waiting on the court with the two
  year date, counted from the entry date as the earliest reading.
- Liquidation dates come from the entry record. The engine does not predict liquidation.
- The check digit of an entry number. No rule is cited, so the file builder will not check one.
- Questions outside the fixed set. The refund desk is code, so it answers six kinds of question and
  lists them when asked anything else. A model reasoner waits on a model key.
- Sending anything. The desk builds an upload file for a person to file. It has no way to submit it.
- Why a release changed. The release list names no source, so the watch lists notices that match as
  candidates and does not say which one caused the change.
- A dollar figure for a change to a measure that depends on facts. The watch counts those products
  and leaves them unpriced.
- Text changes with no duty effect. The watch names a product only when its duty or measures move,
  so a new description or footnote on its line is counted as a miss in the replay and not briefed.

## The study

- Lines that ended before 2024. The line list comes from the schedule store, which holds releases
  from 2024, so a family line that ended earlier is not fetched.
- Why a volume moved. The event study measures timing around dated changes, not their cause.
- Firm behavior and prices paid by buyers. The data are national totals by line and origin.
- An interval on the between part of the origin shift for a family under 60 lines. The simulator
  shows the interval covers short there, so the figure is given with no interval.
- Statutory rates for 2023. The stored schedule starts in force on 29 December 2023, so the gap and
  the timing questions run from January 2024. The dated deviation is in docs/study/deviations.md.
- Country measures for an origin the schedule spells another way. The engine matches the Census
  country name by its words, so a measure that names the same country by another name is not read.
- Census rows for totals and groups of countries. Only single countries are cells.

