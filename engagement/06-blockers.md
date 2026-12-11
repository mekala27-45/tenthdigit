> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Blockers

A role play written by the engineer. Real blockers from the private build log, newest last, with
what unblocked each one.

| Blocker | What unblocked it |
|---|---|
| The repository did not exist when the build started. | Created public and empty from Ajay's browser with his permission, then attached. |
| The GitHub command line token in the session was refused. | Git and the GitHub API work through the session proxy; workflows are started and read through the API. |
| The archive row for the first release of the period links its release with a view address, so the first fetch missed it. | The parser accepts any USITC address that names a release; the second run fetched only that file. |
| Four pairs of releases are served as identical files. | Counted as a warning in dbt and recorded; no guess about why. |
| The warehouse build failed on the runner because the locks folder did not exist. | The pull script creates it. |
| Hugging Face refuses ATLAS without a token, from the session and the runner. | Not unblocked. Waiting on the HF_TOKEN secret. |
| HSCodeComp moved to a new owner name. | The fetch reads the new name and falls back to file paths read from its card. |
| The floor abstained on every product without precedents. | Schedule matches take full weight without precedents, scaled by how many product words the line covers. |
| The proxy in the session refuses the Federal Register and the schedule site. | Both are read on GitHub runners in the fetch and watch workflows. |
| GitHub refused the watch pull request: the repository does not let Actions open one. | Not unblocked. The job pushes its branch and opens an issue; the pull request was opened from the branch by hand. |
