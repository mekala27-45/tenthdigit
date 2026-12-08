-- children: every line under a heading or subheading in force on a date, in code order.
-- Parameters: prefix (digits only), as_of (date).
SELECT code, display, level, indent, description, path, general, special, other, release, valid_from
FROM line_versions
WHERE starts_with(code, $prefix)
  AND length(code) > length($prefix)
  AND valid_from <= $as_of
  AND (valid_to IS NULL OR valid_to > $as_of)
ORDER BY code
