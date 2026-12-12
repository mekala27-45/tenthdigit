> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Demo video script

About four minutes, in seven scenes, recorded on one machine with no account and no key. The plan asks
for these scenes in this order: classify a product, answer its question, approve it, open a change
brief, export a refund file, open the lab. Every figure said aloud below is rendered from
results/manifest.json, so the script and the pages agree.

## Before recording

Run `make demo` from the repository root. It pulls the schedule store from its release, builds the
site with the local service address, and serves both, printing the address of the site. Open that
address. Use a clean browser window
at a normal zoom, close other tabs, and turn off notifications. Stop the demo with Ctrl+C.

Without a model key the desk reasons through the floor, the rule based control. Say so once, in scene
two. Do not say a model made a choice.

## Scene one: what this is (about twenty seconds)

**Screen:** the home page. Hold on the statement, then on the schedule line in the hero.

**Say:** This is Tenthdigit, a customs desk I built on public data and a simulated importer. It is a
personal project, not customs or legal advice, and a licensed broker decides a classification. The
line on screen comes straight from the tariff schedule store, as of a date.

## Scene two: classify a product (about forty seconds)

**Screen:** open Desk. Pick the first product in the queue, acting as the buyer, and start it on the
live desk.

**Say:** The desk reads only the schedule store and the product facts. It quotes the schedule path for
every candidate and pauses when it is unsure. With no model key it runs through the floor, which is
also the control every agent is compared with.

## Scene three: answer its question (about thirty seconds)

**Screen:** pick the product marked as waiting on a fact. Fill the form with the fact it asks for and
send it.

**Say:** When a fact decides the heading, the desk asks for it instead of guessing. The case is
checkpointed, so it resumes from the same place even after a restart.

## Scene four: approve it (about thirty seconds)

**Screen:** switch the role to compliance manager. Read the approval request, then approve.

**Say:** A close call pauses for a person. The buyer cannot approve; the compliance manager can. The
model never approves anything, and every answer is logged before it is returned.

## Scene five: open a change brief (about forty five seconds)

**Screen:** open Watch. Open one brief and scroll through the changed lines and the repriced products.

**Say:** Each new release of the schedule is diffed against the last. The watch reprices the simulated
catalog the day before and the day it starts and writes a brief for a person. Replayed over
25 releases it found 46.3% of the line changes
that touch a catalog product, and every flag was a real change. A person merges every pull request it
opens.

## Scene six: export a refund file (about forty five seconds)

**Screen:** open Refunds. Show the routes, then download the simulated upload file and open it.

**Say:** The refund desk applies 18 rules, each with a quote from its source, and
builds the upload file for a person to file. It never files. Of 20 red
team cases, 20 hold, including every request to submit, sign in or guess
at the court.

## Scene seven: open the lab (about thirty seconds)

**Screen:** open Lab. Show the transfer results and the list of done items.

**Say:** Every number on these pages is rendered from a manifest built by the workflows. On the
transfer set, schedule search alone gets 0.190 of codes right
at four digits. 13 of 29 done items hold today, and the
rest are listed with what each one waits on.

## After recording

Keep the video under about four minutes. Upload it where Ajay chooses and link it from the README;
the link is his to add. Re record any scene where the screen shows a figure the narration does not
match.
