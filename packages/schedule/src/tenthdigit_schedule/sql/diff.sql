-- diff: lines added, removed or changed between two releases, one row per code.
-- Parameters: before, after (release order numbers). A line is changed when its version differs.
WITH b AS (
    SELECT code, display, fingerprint, description, general, special, other, footnotes
    FROM line_versions
    WHERE from_seq <= $before AND (to_seq IS NULL OR to_seq > $before)
), a AS (
    SELECT code, display, fingerprint, description, general, special, other, footnotes
    FROM line_versions
    WHERE from_seq <= $after AND (to_seq IS NULL OR to_seq > $after)
)
SELECT coalesce(a.code, b.code) AS code,
       coalesce(a.display, b.display) AS display,
       CASE WHEN b.code IS NULL THEN 'added' WHEN a.code IS NULL THEN 'removed' ELSE 'changed' END AS change,
       b.description AS description_before, a.description AS description_after,
       b.general AS general_before, a.general AS general_after,
       b.special AS special_before, a.special AS special_after,
       b.other AS other_before, a.other AS other_after,
       b.footnotes AS footnotes_before, a.footnotes AS footnotes_after
FROM a
FULL OUTER JOIN b ON a.code = b.code
WHERE b.code IS NULL OR a.code IS NULL OR a.fingerprint <> b.fingerprint
ORDER BY code
