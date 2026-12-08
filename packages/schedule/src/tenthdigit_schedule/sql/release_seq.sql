-- release_seq: the order number of one release.
-- Parameters: release (name).
SELECT seq
FROM releases
WHERE release = $release
