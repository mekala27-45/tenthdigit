-- line_as_of: the version of one line in force on a date.
-- Parameters: code (digits only), as_of (date). Returns zero or one row.
SELECT code, display, heading, level, indent, description, path, units, general, special, other,
       footnotes, additional_duties, quota_quantity, release, valid_from, valid_to
FROM line_versions
WHERE code = $code
  AND valid_from <= $as_of
  AND (valid_to IS NULL OR valid_to > $as_of)
