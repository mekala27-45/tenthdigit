-- mart_release_changes: per release, how many lines it added, removed or changed.
WITH opened AS (
    SELECT from_seq AS seq, code
    FROM {{ ref('core_line_versions') }}
), closed AS (
    SELECT to_seq AS seq, code
    FROM {{ ref('core_line_versions') }}
    WHERE to_seq IS NOT NULL
), per_code AS (
    SELECT
        COALESCE(o.seq, c.seq) AS seq,
        COALESCE(o.code, c.code) AS code,
        CASE
            WHEN c.code IS NULL THEN 'added'
            WHEN o.code IS NULL THEN 'removed'
            ELSE 'changed'
        END AS change
    FROM opened AS o
    FULL OUTER JOIN closed AS c ON o.seq = c.seq AND o.code = c.code
)
SELECT
    r.seq,
    r.release,
    r.valid_from,
    COUNT(*) FILTER (WHERE p.change = 'added') AS added,
    COUNT(*) FILTER (WHERE p.change = 'removed') AS removed,
    COUNT(*) FILTER (WHERE p.change = 'changed') AS changed,
    COUNT(*) FILTER (WHERE p.change = 'changed' AND SUBSTR(p.code, 1, 2) = '99') AS chapter_99_changed
FROM {{ ref('core_releases') }} AS r
LEFT JOIN per_code AS p ON p.seq = r.seq AND r.seq > 1
GROUP BY r.seq, r.release, r.valid_from
ORDER BY r.seq
