-- stg_line_versions: the store's line versions as written, with types fixed.
SELECT
    code,
    display,
    heading,
    CAST(level AS INTEGER) AS level,
    CAST(indent AS INTEGER) AS indent,
    description,
    path,
    units,
    general,
    special,
    other,
    footnotes,
    fingerprint,
    release,
    valid_from,
    valid_to,
    from_seq,
    to_seq,
    closed_by
FROM read_parquet('{{ var("schedule_store") }}/line_versions.parquet')
