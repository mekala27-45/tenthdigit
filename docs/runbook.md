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

## When a key lands

Ajay sets every key himself as a repository secret, under Settings, Secrets and variables, Actions.
No key is ever pasted in a chat, an issue or a file. Each key below lets one workflow run, started by hand
from the Actions tab.

- HF_TOKEN, a free Hugging Face read token, after accepting the ATLAS dataset terms on its page: run
  fetch-data with source datasets, then evaluate. Track A, the precedent index and their scores follow.
- CENSUS_API_KEY, the free key from the Census Bureau: run fetch-data with source census, then
  study-analyses. The study stops on its own if the plan changed with no dated deviation.
- GEMINI_API_KEY, GROQ_API_KEY or OPENROUTER_API_KEY, any one free tier key: run record-cassettes.
  With no key it ends green and says which keys would record. With one it records the desk cases that
  have no cassette and stores them in the evidence release. Then, on a machine with the repository:
  python scripts/pull_release.py cassettes --run followed by the run number, then python
  scripts/eval_desk.py, then make check, and commit the cassettes with the new results.
- DATABASE_URL from a free Neon project and the two Vercel projects: deploy, set the repository
  variables TENTHDIGIT_SERVICE_URL and TENTHDIGIT_WEB_URL, then run verify-live.
