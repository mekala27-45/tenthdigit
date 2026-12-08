-- history: every version of one line, oldest first, with the release that opened and closed it.
-- Parameters: code (digits only).
SELECT code, display, description, general, special, other, footnotes, release, closed_by,
       valid_from, valid_to, from_seq, to_seq
FROM line_versions
WHERE code = $code
ORDER BY from_seq, valid_from
