-- releases: every release in the store with its row counts, in order.
SELECT seq, release, title, valid_from, source_rows, lines, groups, quarantined, reconciled, source_sha256
FROM releases
ORDER BY seq
