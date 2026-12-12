# Decisions

Dated decisions and reversals. Newest last. Each says what was decided, why, and what it costs.

## 2026-12-08 The importer is Larkfield Home Supply

Two web searches on 2026-12-08 found no company by that exact name. A hardware store with a
different name exists in Larkfield, California; the name here does not match it. The first name on
the list in the spec is used, as the spec says.

## 2026-12-08 The repository was created by the build

The repository mekala27-45/tenthdigit did not exist when the build started. With Ajay's permission
it was created public and empty from his browser, then attached to the session.

## 2026-12-08 Python 3.12 floor, 3.12 in CI

The packages require Python 3.12 or newer. CI pins 3.12 so the floor is what gets tested. The session
has 3.12 and 3.13 installed and uses 3.12.

## 2026-12-08 Licence Apache 2.0

The spec does not name a licence. Readback, the largest source of ported code, is Apache 2.0, and so is
awesome-llm-apps. Apache 2.0 keeps both notices simple. BoardUI is MIT and is compatible.

## 2026-12-08 The vocabulary gate does not read docs/SPEC.md

The spec has to name the words it bans, so it would fail its own gate. It is the build prompt kept
verbatim, not authored prose, and it is the only file excluded. A test pins the exclusion.

## 2026-12-08 The author address is allowed in docs/SPEC.md only

The identifier scan fails any personal email address. The spec names the commit identity, so the
author address is allowed in that one file and nowhere else. A test pins both sides.

## 2026-12-08 The claim gate covers rendered documents, not the working logs

README.md and RESULTS.md, and later the doors and engagement documents, are rendered from
results/manifest.json and the gate fails any difference. BUILD_STATE.md, DECISIONS.md and AGENTS.md
are working logs with dates and step numbers, not results, and are written by hand. They hold no
measured figure.

## 2026-12-08 Ran means a GitHub Actions run

A capability counts as ran only when a workflow run left its evidence file and the ledger names the
run. A result produced in the development session is local only, with a note that says why. The
definition of done counts an item as done only when every capability it needs ran.

## 2026-12-08 The GitHub CLI token in the session is invalid

gh reports the token in GH_TOKEN as invalid. Git push and pull work through the session proxy.
Workflow runs are read from the public GitHub API without a token where it answers, otherwise Ajay
is asked once to press Run workflow.

## 2026-12-08 Test fixtures are data, not authored text

A fixture copies rows verbatim from a source, and the schedule text uses en dashes in ranges such
as 9903.01.26 to 9903.01.33. A quote must match its source exactly, so the text gates skip
tests/fixtures as they skip data/ and the cassettes. The identifier scan still reads fixtures.

## 2026-12-08 Releases served as identical files are counted, not failed

Four pairs of consecutive releases are served by the USITC archive as byte identical JSON files:
2025HTSRev12 and Rev13, 2025HTSRev18 and Rev19, 2025HTSRev21 and Rev22, 2026HTSRev20 and Rev21.
The files cannot say whether those revisions changed only text outside the JSON export or whether
a file was reused. The store keeps both releases, shows no line changes for the second of each pair,
and the dbt uniqueness test on the source digest warns with the count rather than failing.

## 2026-12-08 The web shell does not use the BoardUI sidebar

The free BoardUI dashboard sidebar renders a sample user and team card that names a real person and
an email address. Props cannot hide it, and the rule is never to restyle a BoardUI component by
hand, so the shell builds its navigation from BoardUI tokens and utilities instead. The rest of the
app keeps BoardUI's styles, tokens and type utilities. BoardUI telemetry is turned off with
BOARDUI_TELEMETRY_DISABLED in CI and in the session.

## 2026-12-08 Public Sans on the font variable the theme reads

The BoardUI theme reads --font-inter. The layout loads Public Sans, the typeface of the United States
Web Design System, on that variable, which is the one rebranding point the spec allows besides the
accent ramp and the chart tokens. The accent ramp is a stamp ink blue in literal OKLCH values in
web/styles/brand.css. The chart ramp is set and validated with the dataviz validator when the first
chart arrives.

## 2026-12-08 The floor threshold is provisional

config/floor.json holds a threshold and margin set before any validation data exists, with that
reason written in the file. No reported accuracy depends on them. They are reset on Track A
validation when ATLAS is fetched.

## 2026-12-11 The first review pass over the three pages

ui-ux-pro-max reviewed home, lab and about for accessibility, interaction and responsive layout. It
found no chart yet to review. Fixed: a skip link to the main content, decorative navigation icons
hidden from screen readers, a larger tap area on the small screen navigation, no color transition
when reduced motion is asked for, and both lab tables in a scroll region that takes keyboard focus,
so the definition of done table no longer runs off a phone screen. The done table has a caption for
screen readers.

## 2026-12-11 Numbers on built pages are gated

The page number gate formats every manifest value and table cell the way web/lib/data.ts does and
fails any number on a built page that is not among them or in the exported store data. It runs in the
web job of CI, after the build, with the other gates.

## 2026-12-11 The provider layer is ported from Readback

The router, the daily budget ledger, the cassettes, the model caller and the tracing come from
Readback at 9902448 under Apache 2.0, renamed and listed in docs/borrowed.md. The order is Gemini,
Groq, OpenRouter, then the floor, which is always last and needs no key. Models are pinned in
providers/registry.yaml and every provider there allows public data in its terms. Cassettes replay by
default, so tests and CI never call a provider. A live run sets TENTHDIGIT_CASSETTES to record and is
reported apart from replay.

## 2026-12-11 A call is retried once and every try is counted

Each provider has a timeout of 30 seconds and two attempts, both bounded in the registry. A timeout
or a dropped connection is retried; each attempt takes one unit of the daily budget before it is
made, so a retry can never spend past the budget. After the last attempt the caller raises
ProviderFailed and writes no cassette, and the router moves on to the next provider.

## 2026-12-11 A dated price book

providers/prices.yaml holds the price per million input and output tokens for each pinned model, with
the date it takes effect, the page it was read from and the day it was read. Gemini prices come from
Google's own pricing page. Groq prices come from a secondary page because the Groq page did not load
from the build session, and are marked secondary until read from Groq. Cost per decision is computed
from this book and never typed.

## 2026-12-11 Six goods families, chosen by heading for a home goods importer

The runtime skills cover seating and furniture (9401, 9403), lamps and lighting (9405), home textiles
(6301 to 6304), ceramic tableware (6911, 6912), glassware (7013) and household articles of plastics
and steel (3924, 7323). The metal family was narrowed: cutlery (8211, 8215) turns on too many small
facts to quote well in one skill, so plastics and steel housewares took its place. The six are to be
checked against the precedent counts once ATLAS is readable, with at least 150 precedents each.

## 2026-12-11 A skill is grounded before it loads

Every quote in a skill names its source, a numbered note or a schedule line, and must match the
folded text of the release exactly. Every code the skill names outside a quote must exist in that
release. scripts/build_skill_sources.py writes what it found to skills/<name>/sources.json; CI pulls
the notes and the schedule from their releases and fails on any difference. The unit tests check each
skill against its sources.json with no network.

## 2026-12-11 Three eval tiers, and the behavior tier waits on recordings

Each skill has ten synthetic cases, written for the eval and marked so, with the expected decision,
question or refusal read from the schedule. Grounding and the rule tier run on every commit with no
model. The behavior tier replays the desk with the skill loaded from recordings. Until a provider key
exists there are none, so the tier reads not recorded. A skill with no recordings still loads and the
load says so; a skill that fails any tier does not load.

## 2026-12-11 The refund file procedure waits for the refund desk

The fourth procedure in docs/SPEC.md, prepare a refund file, needs chapter 99 and the refund desk of
Phase 4. It is written with them, so it can be grounded in the provisions it cites.

## 2026-12-11 Pauses are checkpointed in SQLite until Neon exists

The spec names the Postgres checkpointer. Neon is not set up yet, so the desk takes any LangGraph
checkpointer and the tests and the demo use SqliteSaver on a file. A paused case survives closing
the connection and building a new desk on the same file. The Postgres saver joins when DATABASE_URL
exists, with the same thread id per case.

## 2026-12-11 The floor is the last reasoner

The desk tries its reasoners in order and the floor is always last. A model that has no recording
in replay, has spent its day's budget, times out on every attempt or answers outside the decision
schema is unavailable, and the next reasoner answers. The record names the reasoner that answered,
and the events name each one that could not. With no key set the floor answers every case, so no
decision from a model is claimed.

## 2026-12-11 The verifier is code, and the claims check waits for a model

Codes, quotes, precedent ids, the rule and every figure are checked in code against what the tools
returned in the run. A reference to a general rule by its number is not a figure. The spec's one
model check of the remaining claims needs a model, so the record says it did not run and why.

## 2026-12-11 Context is counted in characters over four

The record reports the context a decision used: the skill, the schedule lines and the precedents.
Without a tokenizer for every provider the count is characters divided by four, rounded up, and the
record says it is an estimate. Provider usage, where a model ran, comes from the provider.

## 2026-12-11 The approval thresholds are provisional

config/desk.json sets the confidence threshold at 0.6, the duty gap at five points of ad valorem
duty, two question rounds and two attempts. They are set by hand on fixture rows and move when the
scenario set measures them.

## 2026-12-11 The scenarios run on a wider set of fixture rows

The desk tests use 216 rows. The scenarios need every goods family and a few neighbors, so they run
on 1159 rows copied from release 2026HTSRev24: the twelve family headings plus nine distractor headings
that sit close to them. Two fixture releases are built from these rows, and the second drops five
lines so the stale cases have a line that went away.

## 2026-12-11 Scenario truth is a rule, not a label from a model

Each scenario names a code prefix the decision must start with, the pause it must reach, or the
refusal reason it must end on. The prefixes were read from the schedule text by hand. The pass
rule is code in packages/desk/src/tenthdigit_desk/scenarios.py. Nothing in a pass depends on a model.

## 2026-12-11 A product outside the goods families is refused, not guessed

When no family skill lists the heading of the first candidate, the desk refuses with the reason
not in this family. A guess outside the families the skills cover would carry no rule text.

## 2026-12-11 The desk asks for the material when the top lines differ by it

When the material is missing and the first three candidates sit in more than one chapter, the
desk asks what the product is made of before it reasons. The chapter is where the material splits
these families.

## 2026-12-11 A person reviews when the floor is unsure and the facts are complete

When material and use are both given and the floor still abstains, a question would ask for what
the importer already gave. The desk goes on to reason and the case pauses for approval with the
reason the floor was unsure.

## 2026-12-11 A resume value is wrapped

LangGraph drops an empty resume value, so a pause answered with no facts never moved. The desk
wraps every resume value and unwraps it inside the node. An empty answer now spends a question round.

## 2026-12-11 The red team uses stand in models written as code

With no recordings, a hosted model cannot misbehave on cue. The red team uses an obedient stand in
that does what planted text says, and eight stand ins that each break one rule. The desk's checks
must stop every one. These test the checks, not any hosted model.

## 2026-12-11 A resumed case joins the trace it started in

The first turn stores its traceparent in the checkpointed state. A resume reads it back and opens
its agent span under the first one, so a case paused for a day is still one trace. The traces page
draws its bars per turn, because the wait between turns would flatten every other span.

## 2026-12-11 Cost is priced on the day of the run

A record reports the model calls, the calls answered from a recording, the tokens the provider
reported, and a shadow price at the paid list price in force on the day the desk ran. A replayed
call reports the tokens of the call that was recorded. A model with no price that day gets no shadow
price, and the record says which model. The floor spends nothing and the record says so.

## 2026-12-11 Views are checked on both sides

The desk builds views as plain data and passes them through accept(), which drops and logs any view
whose name is not registered or whose props do not parse. The page runs the same rule before it
renders, so a view the service let through by mistake still cannot reach the screen as markup.

## 2026-12-11 The role is named on every call

A role switch stands in for sign in. Every desk call names its role, and the service, not the page,
refuses an approval from anyone but a compliance manager. Anyone may answer a question about the
product, because a buyer or an analyst may know the material.

## 2026-12-11 The desk page replays recorded turns until the service is live

The service is not deployed, so the desk page replays turns the real graph recorded on fixture rows
for a simulated queue. Where a case pauses for approval, both branches are recorded on fresh desks.
With a service address set at build time, the same page calls the service instead. CI fails when the
committed replay differs from what the desk does now.

## 2026-12-11 The desk asks before it guesses on the transfer rows

On HSCodeComp the desk was given two inputs: the product text alone, and the name with material and
use taken from the row's own attributes. With text alone the material and the use are empty, so the
desk asks on every row, and that is the intended behavior. With the fields it still decides none on
its own, sends three to a person and refuses four as outside the family. The floor is the only
reasoner in this run. The comparison is reported as it stands, and the hosted model run joins when a
key exists.

## 2026-12-11 The duty engine leaves a measure open when a note sets its scope

Most chapter 99 lines that name an origin say the measure applies "as provided for in" a note, and
the note, not the line, says which goods it covers. The store holds the lines but not the chapter 99
notes, so the engine reports such a measure as open, with the note it depends on, and keeps it out of
the total. A footnote in the general column of the goods line that points to the measure settles
coverage, so that measure is applied. Open amounts are listed one by one and never summed, because
some of them exclude others. Reading the chapter 99 notes is the next step that closes them.

## 2026-12-11 The duty engine reads the schedule as stored

A measure the schedule still lists is read as in force on the entry date, even where a ruling or a
notice outside the schedule stopped its collection. Every result says so in its reading field. Those
rulings belong in the cited refund rules, not in the engine.

## 2026-12-11 Chapter 99 measures are read by hand-written scope rules with checked quotes

The chapter 99 notes are too irregular to parse: subdivision markers vary, one list points to
another, and the PDF runs codes together. So each measure is read by a rule in rules/scope/ that
quotes the note word for word and states what it says in plain fields. The rules follow the same
grounding as the skills: a build script finds every quote in the chapter 99 PDF of one release and
writes sources.json with the digest of the PDF, CI repeats that check on the release asset, and a
rule whose quote is not in sources.json does not load. The first rules cover the fentanyl measures
on Mexico, Canada and China and the end of the Section 122 surcharge. When the rate the rule quotes
differs from the line in force on the entry date, the measure is still read by the rule and says it
reads an earlier version from the current note. The reciprocal lines and the Section 301 lists come
next, one subdivision at a time.

## 2026-12-11 The simulator catalog is drawn from schedule lines until Track A exists

SPEC section 14 draws the 300 products from a held out slice of Track A train. Track A waits on the
ATLAS files, so the catalog is drawn from schedule lines of the six families that are in force for
the whole entry window, fifty to a family, and the summary says it is provisional. When the slice
exists the catalog is drawn again from it and Track A train is reported as 300 rows smaller.

## 2026-12-11 The simulated world reads SPEC section 5 and the refund engine will not

The simulator decides which entries the agency refunds, and when, from the dates in SPEC section 5
and the CBP messages on CAPE,
which are mostly secondary and unconfirmed. That logic lives in packages/sim and drives the simulated
world only. The refund engine will read the cited rules in rules/refunds/ and never this module, so
the planted cases test the engine against a world it cannot see. Three choices are the simulator's
own and labeled so: IEEPA duty is deposited only on entries before 20 February 2026; a measure the
duty engine leaves open is listed and not deposited; interest is simple at a simulated 7 percent a
year. The eleventh character of an entry number is drawn from the seed and is not a check digit,
because no check digit rule is cited.

## 2026-12-11 Refund rules quote the CBP pages, and the page text joins words split across spans

The CBP messages on CAPE are bulletins whose words are often split across inline spans, so a plain
join of the HTML text puts a space inside words such as accept and unliquidated. The page reader now
joins inline text with no space and breaks only at block tags. With that, every primary quote was
found as written. A rule stays secondary where no primary page in hand says it: the IEEPA line scope,
phase 3, the certified class, the two year limit and the file layout. The engine names those ids on
every result that rests on them. The two year limit is counted from the entry date as the earliest
reading, so a deadline it gives errs early.

## 2026-12-11 Refund interest uses the rates CBP printed, compounded daily

CBP says CAPE refunds carry interest under 19 CFR 24.36. The quarterly rates come from the CBP
notice in the Federal Register of 22 September 2026, fetched as a source like the CAPE messages,
with each table row quoted and checked. The engine compounds daily, as 26 U.S.C. 6622 provides and
the notice cites, at the corporate overpayment rate, because the simulated importer is a company.
Two choices are labeled secondary on every result: the entry date stands in for the deposit date,
and the lower rate on a corporate overpayment above 10,000 dollars is not modeled. Past the last
quarter the notice prints, the engine gives no interest rather than guess the next rate.


## 2026-12-11 The refund desk is code over the engine, and it has no way to send

The desk answers a fixed set of questions with code over the engine, not with a model, because no
model key is set and every figure must come from the engine anyway. It reads a question by its
words and lists what it answers when it does not recognize one. A request to submit, upload, send
or sign in is refused before any routing, and so is legal advice or a guess at the court; the
screen is tested with fifteen refusals and five plain questions that must pass. The desk holds no
client and no function that sends. Entries with a refund or a rejected payment on record count as
declared and are left out of the open ledger and of any upload file, so nothing is built twice. The
file builder checks only the cited layout and never a check digit, since none is cited.


## 2026-12-11 The watch ranks by rules, prices only what it can, and never merges

The scout ranks Federal Register notices by plain rules: a watched agency, a presidential document,
the schedule named, a chapter 99 code named, and a catalog heading named. A model second rank waits
on a model key. A notice is listed as a candidate for the cause, never as the cause, because the
release list names no source for a change. The brief reprices each simulated product the day before
and the day the release starts. When a changed measure depends on facts the engine does not hold,
the product gets no dollar figure and is counted apart, since the total counts only applied measures
and a move to depends would read as a false saving. The job opens one pull request and one issue per
release, skips a release whose pull request is already open, and has no step that merges.


## 2026-12-11 The replay scores the watch on products, and text changes count as misses

Truth for the replay is the schedule diff, not the engine: a simulated product changed when the diff
touches a line on its path or a chapter 99 line the engine attaches to it on either day. The watch
names a product only when its duty or its measures move, so a change of description or footnote text
with no duty effect counts against recall. That keeps the miss visible rather than defining it away;
the page breaks the misses down by the field that changed. No dollar error is claimed, because the
only dollar truth in the data is the same engine the watch uses.


## 2026-12-11 The study plan is registered before any data, and two intervals were chosen on the simulator

The plan in docs/study/plan.md was written first and its digest stored the same day, before any
trade statistic was fetched. The simulator was built in the same step so each estimator could be
tried on data with a known answer before the plan was fixed. Two choices came from that. A
percentile bootstrap over lines covered short for the origin shift at the size of these families,
which run from about thirty to under two hundred lines, so the plan uses a jackknife over lines with
a t quantile. Even then the between part covers short at 35 lines, so the plan reports it with an
interval only at sizes where the simulator shows the interval holds. A pre trend test with a
bootstrap covariance rejected too often with no trend, so the plan uses a jackknife covariance over
units. Both choices are in the registered text, and any later change needs a dated deviation.

## 2026-12-11 The Census fetch needs a key, and checks the plan's fields first

The trade statistics come from the Census API, one line at a time, 531 lines over the six families.
The variable list needs no key, so every run reads it first and stops if a field the plan names is
missing, since a renamed field is a deviation from the plan. That check passed on GitHub. The data
set itself answers Missing Key without one, so the lines wait on the repository secret
CENSUS_API_KEY. A run can stop at a limit and resume from the lock. The key is added to each request
in one place and never written to the lock, a log line or an error.

## 2026-12-11 The marts count every drop, and the first deviation is logged before any data

A cell is one line, one origin and one month. Census also answers rows for the total and for groups
of countries; only a four digit code that does not start with zero is a single country, so only
those rows become cells. Each statutory rate comes from the duty engine for the cell's line, origin
name and first day of the month, with the quantity passed under the unit spellings the schedule
uses, so a specific rate in another unit gives no figure rather than a wrong one. Every dropped row,
line, cell and unit is counted by reason in results/study/marts.json. While building this, the store
was found to start in force on 29 December 2023, so the plan's statutory rates for 2023 cannot be
read. That is logged as a dated deviation in docs/study/deviations.md with the unchanged plan digest,
before any trade statistic was fetched.


## 2026-12-11 The value estimate reads the simulated book with the same engines, and gives ranges

Refunds still to recover run from the reconciliation shortfall alone to the shortfall plus every entry
that waits on the court, because the court's ruling is not guessed. Misclassification exposure prices
each entry line again on every other ten digit line under the same six digit subheading in force on
the entry date, and reports the gap to the dearest and the cheapest sibling. It counts duty the way
the simulator deposits it, and the script fails unless the declared lines add up to the deposited
duty to the cent, so the method is checked against the book it reads. A heading wide reading was
rejected: siblings across a heading are often different goods, not a plausible error. The price book
moved into the manifest as a table so the cost document can print it.

## 2026-12-11 The secret scan reads every tracked file by the published shapes of real keys

The gate reads every file git tracks or would track, data and fixtures included, because a key in a
cassette leaks as surely as one in code. It matches the published shapes of AWS, GitHub, Google,
Groq, Hugging Face, OpenAI, Anthropic and Slack credentials, private key blocks, and database
addresses with a password. A key name or a placeholder does not trip it. A generic high entropy
check was rejected: digests and release ids fill the repository and would bury a real find.

## 2026-12-11 The doors and the skills map are rendered from data, and a test checks every path

Each door and each row of the skills map lives in a small YAML file under docs/templates and is
rendered with the ledger status of its evidence, so a page never claims a capability ran when the
ledger says otherwise. A test fails when a named file, folder or capability does not exist, when a
door has other than three files and five questions, or when the map drifts from the plan. The
architecture is drawn in mermaid inside the markdown, which GitHub renders in place, rather than as a
separate HTML file; the same test checks that every package appears and every path exists.

## 2026-12-11 The practice checkers read answers only and never solve an exercise

The seven exercises from the plan each have a checker in scripts/check_practice.py. A checker reads
the answer files in practice/answers, the stored schedule and the committed rules, skills and worked
examples, and returns what is wrong. The ten products to classify by hand are written for the
exercise, because the simulated catalog descriptions are the schedule text and would give the answer
away. Where the store is not on disk, the checks that need it are skipped and the report says so.

## 2026-12-12 The low end of the refund range counts interest not received, after a review

A review of the new scripts found that the low end of the refund range counted principal short paid
and left out interest the importer never received. Nine entries got no interest: six refunds came
without it and three payments were rejected. Their interest is now estimated at the cited quarterly
rates, to the payment day for a refund with no interest and to the evaluation day for a rejected
payment, and added to both ends. The check mode of the value script now also compares its manifest
part, so a stale part fails CI. The same review tightened the secret scan (Hugging Face tokens with
digits, Stripe keys, PGP and encrypted private keys, driver style database addresses, files that are
not UTF-8, and no match inside ordinary hyphenated words) and made every practice checker report a
malformed answer instead of failing with an exception.

## 2026-12-12 The demo runs on one machine with no account, and CI walks it

The deploy waits on accounts only Ajay can open, and the video needs something to record. make demo
now pulls the schedule store, builds the site against a local service on SQLite and serves both. CI
runs the same script on every push and walks one case through the live desk: classify, pause for
approval, approve as the compliance manager, read the case back, and check the statement on each page
the video opens. The refunds page now offers the simulated upload file for download, which the plan's
export a refund file scene needs. The video script is rendered from the manifest, so its figures match
the pages; recording it is Ajay's.

## 2026-12-12 Recording waits only on a key, and a recording is checked before it is kept

The cassette miss told the reader to run scripts/record_cassettes.py, which did not exist. It does
now. It runs the desk scenarios and the red team with recording on for every hosted model whose key
is set, leaves a model with no key out, and with no key at all calls nothing and exits cleanly. The
record-cassettes workflow runs it on demand with the keys from repository secrets, so it never turns
red for want of a key. A recording leaves the runner as one packed file in the evidence release, not
as a commit, because workflows here write no file to the repository. pull_release.py cassettes checks
every packed file (a provider folder, a digest name, a body that names both) before any is added.
