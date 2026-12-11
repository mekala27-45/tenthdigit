> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Write the as of query

Write two queries over the line_versions table of the schedule store, without looking at the ones in
packages/schedule.

- answers/as-of-query/as_of.sql: the version of one line in force on one date. Parameters $code
  (digits only, no dots) and $as_of (a date). It returns zero or one row with at least the columns
  code, release, valid_from and general.
- answers/as-of-query/history.sql: every version of one line, oldest first. Parameter $code. It
  returns at least the columns release, valid_from and general.

The checker runs both on the store for the three known changes pinned in the tests, on the day
before and the day of each change, and compares every row with what the store itself answers. It
needs the store on disk.
