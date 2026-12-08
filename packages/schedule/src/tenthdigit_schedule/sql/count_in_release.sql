-- count_in_release: how many lines are part of one release.
-- Parameters: seq (release order number).
SELECT count(*) AS lines
FROM line_versions
WHERE from_seq <= $seq
  AND (to_seq IS NULL OR to_seq > $seq)
