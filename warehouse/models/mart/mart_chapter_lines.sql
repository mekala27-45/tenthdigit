-- mart_chapter_lines: lines in force per chapter in the newest release.
SELECT
    chapter,
    COUNT(*) AS lines,
    COUNT(*) FILTER (WHERE level = 10) AS statistical_lines
FROM {{ ref('core_line_versions') }}
WHERE is_open
GROUP BY chapter
ORDER BY chapter
