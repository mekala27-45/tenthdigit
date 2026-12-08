-- core_line_versions: line versions with the chapter, whether the version is in force today,
-- and whether it lasted at least one day.
SELECT
    v.*,
    SUBSTR(v.code, 1, 2) AS chapter,
    (v.valid_to IS NULL) AS is_open,
    (v.valid_to IS NULL OR v.valid_to > v.valid_from) AS was_in_force
FROM {{ ref('stg_line_versions') }} AS v
