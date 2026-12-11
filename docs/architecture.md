> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Architecture

Three diagrams: how the parts fit, what happens in one desk case, and the life of a refund claim.
Each box names a folder or file in this repository, and tests/render/test_architecture.py fails when
a path named here does not exist or a package is missing from the first diagram.

## How the parts fit

Public sources come in through workflows that lock each file by its digest. The schedule store is the
one place every agent reads the schedule from, as of a date. The desk, the watch and the refund desk
each prepare work for a person; none of them files anything.

```mermaid
flowchart LR
  subgraph sources[Public sources]
    hts[Tariff schedule releases]
    fr[Federal Register notices]
    comp[HSCodeComp]
    census[Census trade tables]
  end
  subgraph ingest[Ingest]
    fetch[packages/schedule fetch]
    wh[warehouse dbt models and tests]
  end
  store[(packages/schedule store)]
  subgraph tools[Tool servers]
    tsrv[packages/tools schedule server]
    psrv[packages/tools precedents server]
  end
  floor[packages/models floor]
  subgraph agents[Agents]
    desk[packages/desk graph]
    watch[packages/watch pipeline]
    refunds[packages/refunds desk]
  end
  duty[packages/duty engine]
  rules[(rules: refunds, scope, watch)]
  sim[(packages/sim simulated importer)]
  prov[packages/providers router and ledger]
  skills[skills folder, loaded by packages/skills]
  api[packages/api service]
  web[web workbench]
  study[packages/study]
  bench[packages/bench]
  trace[packages/tracing]
  hts --> fetch --> wh --> store
  comp --> bench
  fr --> watch
  census --> study
  store --> tsrv --> floor --> desk
  prec[(packages/precedents index)] --> psrv --> floor
  skills --> desk
  prov --> desk
  desk --> trace
  store --> duty
  rules --> duty
  rules --> refunds
  duty --> watch
  duty --> study
  sim --> refunds
  sim --> watch
  floor --> bench
  desk --> api --> web
  refunds --> web
  watch --> web
  study --> web
```

## One desk case

A person asks; the desk retrieves, may pause for a fact, reasons once, checks its own answer in
code, and pauses again for approval when the case is close. The model never approves.

```mermaid
sequenceDiagram
  actor P as Person
  participant W as web workbench
  participant A as packages/api service
  participant D as packages/desk graph
  participant T as packages/tools servers
  participant R as packages/providers router
  P->>W: product facts and an as of date
  W->>A: start a case
  A->>D: intake screens the ask
  D->>T: retrieve candidates in force, with quoted lines
  D-->>P: clarify pauses with one question when a deciding fact is missing
  P->>D: the answer resumes the case
  D->>R: reason asks the first eligible provider for one typed decision
  D->>D: verify checks quotes, codes and figures in code
  D-->>P: decide pauses for approval when the case is close
  P->>D: approve, with a name
  D->>A: record keeps the decision and the version of every source
  A->>W: typed views
```

## The life of a refund claim

The refund engine routes each entry by the cited rules as of a day. It prepares the upload file for
a person to file and follows what was paid. It never files.

```mermaid
stateDiagram
  [*] --> Entry
  Entry --> Routed: the engine reads rules/refunds
  Routed --> FirstPhase
  Routed --> SecondPhase
  Routed --> ThirdPhase
  Routed --> WaitingOnCourt
  Routed --> NoRoute
  FirstPhase --> UploadFile: packages/refunds upload
  SecondPhase --> UploadFile
  ThirdPhase --> UploadFile
  Routed --> AtRisk: the route closes within the horizon
  AtRisk --> UploadFile: filed before it closes
  UploadFile --> FiledByAPerson: a person files, the desk never does
  FiledByAPerson --> PaidInFull
  FiledByAPerson --> Short
  FiledByAPerson --> MissingInterest
  FiledByAPerson --> RejectedPayment
  WaitingOnCourt --> Routed: the court rules
  PaidInFull --> [*]
```
