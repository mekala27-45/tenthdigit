-- A version never closes before it opens.
SELECT code, from_seq, to_seq
FROM {{ ref('core_line_versions') }}
WHERE to_seq IS NOT NULL AND (to_seq <= from_seq OR valid_to < valid_from)
