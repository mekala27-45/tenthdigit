-- core_releases: releases with the day each one stopped being the newest.
SELECT
    seq,
    release,
    title,
    valid_from,
    LEAD(valid_from) OVER (ORDER BY seq) AS valid_to,
    source_rows,
    lines,
    groups,
    quarantined,
    reconciled
FROM {{ ref('stg_releases') }}
