> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Portability

A role play written by the engineer for a fictional client, Larkfield Home Supply. How the same design sits
on a cloud platform the client already runs. Nothing here is built; the build uses free tiers only.

## What moves and what stays

The design has four kinds of part. Each maps to a managed service on any of the large clouds, and
none depends on a feature only one of them has.

| Part | In this build | On a client's cloud |
|---|---|---|
| Read only artifacts: the schedule store, the index, model files | GitHub release assets named by digest | Object storage, with the digest as the key and versioning on |
| State: paused cases, decisions, approvals, the answer log, budgets | SQLite on disk, Neon Postgres when deployed | The client's managed Postgres, private network only |
| The service | FastAPI in one container | The client's container service, behind their identity provider |
| Jobs: fetch, build, watch, evaluate, study | GitHub Actions workflows with secrets | The client's scheduler or pipeline service, with secrets in their vault |
| Models | Free tiers behind the provider router, and the floor | The client's approved model endpoint, added as one more provider in the router |
| Traces | Parquet files with the generative AI span names | The client's tracing backend over OpenTelemetry |

## What does not change

- The graph, the verifier and the approval rule.
- The rules as cited data, and the gate that refuses a rule with no source.
- The duty engine and the refund engine. They are plain code over files.
- The never file rule. On a client's cloud there is still no path to a customs system.

## What changes

- Identity. The role switch becomes the client's single sign on, and the approval record names the
  person the identity provider names.
- Network. The service and the database sit in a private network. Only the web app is public, and
  only inside the client.
- Keys. They move from repository secrets to the client's vault, read by the jobs at run time.
- Data residency. The client decides where entries may live. The schedule, notices and trade
  statistics are public and can sit anywhere.

## The order to move it in

- The artifacts, because everything reads them and they never change once written.
- The database, with the migrations that already exist.
- The service, pointed at both.
- The jobs, one at a time, each checked against the evidence its GitHub run wrote.
- The model endpoint last, because the floor keeps the desk working without one.
