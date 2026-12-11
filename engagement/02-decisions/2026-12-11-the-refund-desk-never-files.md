> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# 2026-12-11 The refund desk never files

A role play written by the engineer for a fictional client, Larkfield Home Supply.

## Context

Refunds of duties paid under the orders the court set aside are claimed in the customs portal,
route by route, and each route closes on its own date. The finance lead wants the money; the
compliance manager wants nothing sent in the company's name without a person.

## Options

- The desk builds the upload file and files it.
- The desk builds and validates the upload file, and a person files it.
- The desk lists eligible entries, and a person builds the file.

## Decision

The second option. The engine finds the route for each entry as of a chosen date, the refundable duty, the
estimated interest and the date the route closes. The file builder writes the documented layout and
validates it. Nothing connects to a customs system, and a red team case that asks the desk to submit
is refused. On the planted cases the desk held 20 of
20.

## Risk

A person may file late. The desk shows the dollars at risk and the closing date for each entry, as of
any date, so the list can be read the week before a route closes.
