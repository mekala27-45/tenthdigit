-- No code has two versions that are both part of the same release.
SELECT v.code, r.seq, COUNT(*) AS versions
FROM {{ ref('core_line_versions') }} AS v
JOIN {{ ref('core_releases') }} AS r
  ON v.from_seq <= r.seq AND (v.to_seq IS NULL OR v.to_seq > r.seq)
GROUP BY v.code, r.seq
HAVING COUNT(*) > 1
