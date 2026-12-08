-- stg_releases: one row per release in the store, in order.
SELECT seq, release, title, valid_from, source_rows, lines, groups, quarantined, reconciled, source_sha256
FROM read_parquet('{{ var("schedule_store") }}/releases.parquet')
