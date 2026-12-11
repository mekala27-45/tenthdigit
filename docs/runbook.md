# Runbook

## The watch job

The watch workflow runs every day at 13:17 UTC. It reads the schedule release list and the Federal
Register. On a quiet day it writes one line to the run summary and opens nothing. When a new release
exists it fetches it into the data-schedule release, rebuilds the store, writes a brief for each new
release against the one before, and opens a pull request with the brief, the new lock and the watch
state, and an issue that points to it. A person reviews and merges. The job never merges.

- Replay one pair: run the watch workflow by hand with an earlier and a later release name. The pull
  request is titled as a replay and leaves the watch state alone.
- No second pull request: when one with the same title is open, the job opens nothing new.
- After a merge: run build-warehouse so the store-schedule release holds the new release too.
- Turned off by GitHub: GitHub pauses a scheduled workflow in a repository with no activity for sixty
  days. Open the Actions tab, choose watch, and press Enable workflow. A push to main also counts as
  activity.
- If the pull request is not opened: the repository setting that lets Actions open pull requests may
  be off. The branch is still pushed and the issue names it, so a person can open the pull request
  from the branch.
