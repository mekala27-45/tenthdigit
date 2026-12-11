> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# 2026-12-11 The watch opens a brief and never merges

A role play written by the engineer for a fictional client, Larkfield Home Supply.

## Context

The schedule had many releases this year, and the importer found out about some changes only at
entry. The import operations lead wants to hear about a change the day it is published.

## Options

- A daily job that updates the store and the prices directly.
- A daily job that writes a brief and opens a pull request, and a person merges it.
- A person checks the release list by hand.

## Decision

The second option. The watch reads the release list and the Federal Register every day, reprices the
catalog against the new release, and opens a pull request with the brief and an issue that points to
it. A person merges. Replayed over 25 releases it found
644 of 1,390 changed products.

## Risk

GitHub may refuse to let the job open its pull request. When it does, the job still pushes its
branch and the issue names it, so a person can open the pull request by hand.
