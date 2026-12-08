-- stg_quarantine: rows that could not be read, with the reason.
SELECT release, position, htsno, reason
FROM read_parquet('{{ var("schedule_store") }}/quarantine.parquet')
