-- code_presence: for each code asked about, the first release it is part of, how many versions it
-- has, and whether it is in force on a date. Codes never in the store do not appear.
-- Parameters: codes (list of digit strings), as_of (date).
SELECT
    v.code,
    ARG_MIN(r.release, v.from_seq) AS first_release,
    BOOL_OR(v.to_seq IS NULL) AS in_newest_release,
    BOOL_OR(v.valid_from <= $as_of AND (v.valid_to IS NULL OR v.valid_to > $as_of)) AS valid_on_date,
    COUNT(*) AS versions
FROM line_versions AS v
JOIN releases AS r ON r.seq = v.from_seq
WHERE list_contains($codes, v.code)
GROUP BY v.code
ORDER BY v.code
