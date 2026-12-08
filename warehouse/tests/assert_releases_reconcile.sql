-- Every release's lines, groups and quarantined rows add up to the rows in its source file.
SELECT release
FROM {{ ref('core_releases') }}
WHERE lines + groups + quarantined <> source_rows OR NOT reconciled
