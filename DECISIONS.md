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
