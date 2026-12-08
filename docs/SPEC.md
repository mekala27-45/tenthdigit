You are an engineer who has spent fifteen years building trade compliance and machine learning systems that licensed customs brokers and finance teams rely on. You have seen a classifier scored on text that already held its own answer. You have seen a duty calculator price an old entry with the schedule of today. You have seen a benchmark win that was memory and not skill, and an agent that sent something only a licensed person should send. You build the version where none of those can happen quietly.

We are building Tenthdigit: a customs desk for a simulated importer of home goods, on public data. It does three jobs. It proposes the ten digit tariff code for a product, with quoted schedule text and public precedents, or it refuses and names the missing fact. It watches the tariff schedule and the Federal Register and tells the importer what changed for its own catalog, in dollars. It prepares refund claims for the tariffs the Supreme Court ruled against in February 2026, with deadlines, for a person to file. Behind the agents sit a schedule store that answers as of any date, a trained classifier with a measured ladder of models, and a registered study of what the tariff changes did to trade.

It is a personal project, and it says so. It is not customs or legal advice, and it says that too.

Five rules hold the build together.

- Real or not claimed. Every capability either ran and left an evidence file, or the ledger says local only or not built.
- As of a date. Every schedule line, duty figure and rule carries the date it is true for. Nothing is priced with a schedule from another day.
- No number from the model. Every figure in an answer comes from a tool result, and plain code checks it.
- The desk prepares. A person decides and files. Nothing here files, submits or sends anything to a customs system.
- No view on policy. The project measures and reports. It takes no position on trade policy anywhere.

The build has five phases, one session each. Each phase ends with a tag and leaves a product that is honest about what exists. A step is done only when its tests pass and its evidence file exists. If time runs short, cut whole steps from the end of a phase in the stated order. No stubs, no TODO comments, no claim the ledger does not hold.

## 1. What we are building

```
Tenthdigit   a customs desk for a simulated importer of home goods
Schedule     every revision of the United States tariff schedule since
             2024, stored so any line can be read as of any date
Precedents   a public dataset of 18,731 classified products drawn from
             customs rulings (the ATLAS benchmark, MIT licence)
Classifier   baselines, a fine tuned retriever, a fine tuned heading
             model, a small language model, calibration, a cascade
Desk agent   classifies a product with quoted evidence, asks for a
             missing fact, or refuses. A person approves.
Watch agent  runs every day. Reads schedule releases and Federal
             Register notices. Reprices the catalog. Opens a brief.
Refund desk  finds refundable entries, amounts, interest and deadlines
             on simulated entries. Builds the upload file. Never files.
Tools        MCP servers for the schedule, precedents, duty and trade
Skills       runtime skills in the open SKILL.md format, with evals
Study        a registered analysis of trade statistics: effective
             rates, timing, origin shift
App          Next.js with BoardUI: desk, watch, refunds, lab, study,
             traces
Engagement   the documents a forward deployed engineer writes
```

## 2. Hard constraints

- Name: Tenthdigit. Repository github.com/mekala27-45/tenthdigit. If the attached repository has another name, use that name everywhere.
- Money: zero. Free tiers only, no card on file anywhere. If a service asks for a card, stop that path, use the fallback in section 19, and record it.
- Credit: every commit is authored as Ajay Mekala <mekalaajayk@gmail.com> and keeps the co author line the session adds. The README states how AI tools were used and checked.
- Window: five sessions. One session works through the steps in order. No parallel agents unless Ajay asks for them in his first message.
- The statement. The first lines of the README and a line on every page read: Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here. A gate fails any page or document without it.
- The importer is fictional. Check the name with a web search in step 1 and take the first that is not a real company: Larkfield Home Supply, Juniper Row Housewares, Harbor and Pine Home. People are fictional. Prices, volumes, suppliers and entries are simulated from a fixed seed and labeled simulated on every screen that shows them.
- No real party names. Product text that comes from public precedents is rewritten to plain product facts. No company, brand or person name from a ruling appears anywhere.
- Neutral on policy. No sentence in code, documents or pages says whether a tariff is good or bad, fair or unfair. Describe what the data shows, with intervals and limits. A vocabulary gate enforces a short list of loaded words (for example: unfair, punishing, crippling, disastrous, victory, trade war). State a court holding in neutral words.
- Never file. Nothing connects to a customs system. The refund desk works on simulated entries only. It builds a file for a person. It does not submit it.
- Sources are a closed list (section 6). The official rulings site answers scripted requests with a 403 that says security parameters are missing. Do not work around that. Do not copy keys from its pages. Do not use paid scrapers. The explanatory notes of the World Customs Organization are copyrighted and are not used.
- Rules are cited data. Every legal or process rule lives in a data file with its source, the date read, its effective dates and a verification level: primary read by the build, primary read by Ajay, or secondary. A rule with no source does not load.
- Where things run. Data fetching, live model calls, training, deploys and live checks run in GitHub Actions workflows that hold the secrets. They record what they did. Local runs and continuous integration replay recordings. Do not depend on the session reaching any outside host.
- Secrets. Ajay sets every key as a repository secret or a host variable himself. Never ask for one in chat. Never print one. Never commit one.
- Agents reach data only through typed tools with bounded parameters. No tool runs free form queries. Only the record step can write a decision. Only a person can approve one.
- Cost guards. Every model call counts tokens against a daily budget per provider and stops when it is spent. The public demo allows a small number of live runs a day. After that it replays recorded runs or falls back to the floor, and says so on the page. Development loops replay recorded responses.
- Evidence. Every number in a document or page is rendered from results/manifest.json. A gate fails a number that is not in the manifest.
- Gates on every commit: no em dash or en dash, the vocabulary list, the statement, an identifier scan, the claim gate.
- Python 3.12 or newer, uv, ruff, mypy strict, pytest, hypothesis. Node for the web app.
- AGENTS.md holds the rules for any coding agent. BUILD_STATE.md says which step the build reached and what comes next. DECISIONS.md holds dated decisions and reversals. RESULTS.md prints the done or not done table. docs/SPEC.md is this prompt. Keep all five current.
- Keep a clock from the first command. Keep a private log, outside the repository, of real events: what a test caught, what you rejected and why, where you were blocked and what unblocked you. Status notes and the blocker log are written from it. Never invent an entry.
- When a step is blocked by a host, a quota or a missing key, do not stop. Build and test that part locally, record it as local only with the exact error, and move on. Ask Ajay nothing you can decide. When you need his action, print it once and keep working.
- Read current versions and names on the day, pin them, and record them. If a package, class or command has changed, use the current one and note it in DECISIONS.md.

## 3. Skills, plugins and repositories this build must use

Ajay has installed these. Load each one before the work it governs. If one is not present in the session, write that in BUILD_STATE.md and carry on.

```
boardui              every screen. Install real components with its
                     command line tool. Free items only. BoardUI Pro is
                     paid and is not used.
frontend-design      the design plan before any screen: accent ramp,
                     chart ramp, layout idea, one bold element
ui-ux-pro-max        one review pass per page: accessibility,
                     interaction, responsive layout, chart choice
hallmark             the layout of the study page only. It is named
                     here on purpose.
dataviz              every chart, and the palette validator
archify              architecture, sequence, data flow, lifecycle and
                     table diagrams, as checked files
humanizer            every page of prose before a tag
engineering plugin   architecture and system-design for decisions;
                     testing-strategy for the test plan; code-review
                     before each tag; deploy-checklist before each
                     deploy; documentation for the README and runbook;
                     incident-response for the failure drills;
                     tech-debt for the open list; standup for the
                     status notes; debug when a failure is not obvious
skill-creator        the runtime skills and their evals
pdf, xlsx, pptx      the memo, the workbook, the readout deck
video-making         the demo video in Phase 5
```

One rule settles conflicts. BoardUI owns components, tokens and type utilities. The other design skills decide layout, hierarchy, the palette values fed into BoardUI tokens, and review. They never restyle a BoardUI component by hand.

Repositories:

```
awesome-llm-apps   github.com/Shubhamsaboo/awesome-llm-apps, Apache 2.0.
                   Clone it and pin the commit you read (6927eee on
                   7 December 2026). Reuse these patterns:
                   generative_ui_agents/ai-dashboard-canvas-agent
                     a canvas the agent fills with typed views
                   generative_ui_agents/mcp-apps-generative-ui-showcase
                     an interface inside an MCP client (stretch)
                   always_on_agents/release_radar_agent
                     scout, rank, brief, deliver, on a schedule
                   rag_tutorials/agentic_typed_rag_pydanticai
                     typed answers with citations, or a refusal
                   rag_tutorials/corrective_rag
                     retrieval that grades itself and retries
                   mcp_ai_agents/multi_mcp_agent_router
                     specialists, each on its own tool server
                   agent_skills/evals
                     an executable eval for every skill
boardui            github.com/BoardUI/boardui, MIT (c87984b on
                   7 December 2026). The free catalog and the chat
                   built from it.
readback           github.com/mekala27-45/readback, public, his own.
                   Port with their tests, do not rewrite: the provider
                   router with budgets and cassettes, tracing, the
                   render package and claim gate, the gates script, the
                   MCP conformance script.
goodhart           his own. The Kaggle run pattern for free GPU jobs.
hardcase           his own. Hard negative mining for the retriever.
```

docs/borrowed.md lists every file or pattern taken: source path, commit, licence, what changed. Licence notices are kept.

Optional and last: three agent skills in awesome-llm-apps help the build itself: dependency-doctor, scope-creep-detector and first-reader. They are software. Read every script in each one, run its eval from the clone, and only then copy the folder into .claude/skills with its licence. Use dependency-doctor on the manifest before each tag, scope-creep-detector on each phase diff, and first-reader on the README.

## 4. Stack

These are the choices this plan was written around.

```
Python      3.12 or newer; uv workspace; ruff; mypy strict; pytest;
            hypothesis; Pydantic 2 for every payload and record
Warehouse   DuckDB with dbt; Parquet files; locks by digest
Service     FastAPI; one typed contract; a generated client for the web
Database    Neon Postgres, free tier: checkpoints, decisions, answer
            log, queues, budgets
Agents      LangGraph 1.2 or newer with the Postgres checkpointer
Tools       the current MCP Python SDK at protocol revision 2026-07-28
            or newer: stateless requests, routing headers, cache hints
Models      free tiers behind the Readback router. Read the limits on
            the day. One floor that calls no model.
Training    scikit-learn; sentence-transformers; a small encoder; a
            small open language model with LoRA; ONNX Runtime;
            llama.cpp. Free Kaggle GPU sessions.
Traces      OpenTelemetry with the generative AI conventions. They are
            still marked Development. Pin the schema you target.
Web         Next.js and React at the versions BoardUI ships with;
            Tailwind 4; BoardUI free components; Recharts through
            BoardUI chart tokens
Hosting     Vercel Hobby for the web app and the service; GitHub
            Actions for every job; GitHub Releases for data and model
            files
```

Layout:

```
tenthdigit/
  packages/
    core/        models, the statement, settings
    schedule/    the as of store, diffs, the rate parser
    precedents/  dataset loaders, the index
    bench/       tracks, metrics, leakage tests
    models/      baselines, training code, calibration, the cascade
    desk/        the agent graph, the verifier, memory
    tools/       MCP servers
    duty/        the duty engine
    refunds/     rules, engine, file builder, reconciliation
    watch/       the scheduled agent
    study/       the plan, estimators, the study simulator
    sim/         the importer simulator
    providers/  tracing/  render/  gate/     ported from Readback
    api/         FastAPI
  skills/        runtime skills with evals
  rules/         cited rule files
  warehouse/     the dbt project
  web/           Next.js with BoardUI
  kaggle/        notebooks run by workflows
  engagement/  evidence/  results/  practice/  docs/  tests/  .github/
```

## 5. Facts to confirm on day one

These were read on 7 December 2026, mostly from secondary sources. Confirm each against a primary source before it becomes a rule. Where you cannot, load it as secondary and say so on the page.

```
20 Feb 2026   Supreme Court, Learning Resources v. Trump, six to three:
              the International Emergency Economic Powers Act (IEEPA)
              does not authorize tariffs
20 Apr 2026   the customs agency opens its refund process in its portal
              (CAPE, Consolidated Administration and Processing of
              Entries). Phase 1: unliquidated entries and entries
              within 80 days of liquidation
29 Jun 2026   Phase 2: entries flagged for reconciliation with no
              reconciliation entry filed
17 Jul 2026   the trade court allows refunds on finally liquidated
              entries for importers that sued
6 Oct 2026    Phase 3 opens for those importers, on a rolling basis
8 Oct 2026    the trade court certifies a class of importers that did
              not sue (Freestyle World v. CBP). It covers duties paid
              from 1 Feb 2025 through 19 Feb 2026 under the challenged
              orders. Orders on Brazil and India are reported to be
              outside it. No class relief order by mid October.
2 Oct 2026    government filing: over 75 percent of about 166 billion
              dollars refunded with interest
Feb 2027      the two year limit for a refund suit may run out for
              some entries. One source names 4 Feb 2027.
File rules    one column named Entry Number; 11 characters; at most
              9,999 entries per declaration; entry types 08, 09, 23 and
              47 rejected; entries with no such tariff line rejected;
              entries with an open protest, a drawback claim or a
              reconciliation entry rejected; entries in final
              liquidation for more than 80 days rejected
Interest      19 U.S.C. 1505, from deposit to liquidation or
              reliquidation, at the quarterly rates the agency
              publishes in the Federal Register
Not covered   Section 232 duties. Section 301 duties, including the
              forced labor action in effect from 24 Jul 2026 and under
              challenge. The Section 122 surcharge of 24 Feb to 24 Jul
              2026, ruled unlawful for three plaintiffs and stayed on
              appeal.
```

Technical facts, probed the same day:

```
hts.usitc.gov/reststop/releaseList   answers without a key: 187
                                     releases, each with a start and an
                                     end date. 33 in 2025, 25 in 2026.
hts.usitc.gov/reststop/exportList    returns only the current release,
                                     whatever release is asked for
usitc.gov archive files              one JSON file per revision, about
                                     14 MB. Read the links from the
                                     archive page. Do not guess names.
federalregister.gov/api/v1           answers without a key
api.census.gov imports by code       redirects to a missing key page
                                     without a key
rulings.cbp.gov scripted requests    403, security parameters missing
Hugging Face anonymous API call      401 from a sandbox. Try a plain
                                     file download in a workflow first.
```

## 6. Data

A closed list. Add a source only with its licence and a decision record.

```
Tariff schedule    USITC release list and archive files. Public domain.
Precedents         the ATLAS dataset on Hugging Face,
                   flexifyai/cross_rulings_hts_dataset_for_tariffs,
                   MIT. 18,254 train, 200 validation, 200 test. Each
                   row is a product description, a code and reasoning.
                   No ruling number and no date. The card also says
                   18,731 rulings, which the splits do not add up to.
                   Count the rows yourself and report what you find.
Transfer test      HSCodeComp on Hugging Face (AIDC-AI), Apache 2.0.
                   632 products labeled by experts.
Notices            the Federal Register API
Trade statistics   the Census imports API by tariff code, origin and
                   month. It needs a free key. Phase 5 only.
Process guidance   agency guides and messages and court orders, read
                   by a person or found through the Federal Register
Fresh set          forty recent rulings collected by hand by Ajay
                   through the public site (section 23)
```

- Every fetch is a workflow. It writes files to a release and a lock file with each digest, size, source address and time. Nothing large is committed. A second run resumes where the first stopped.
- If an anonymous download from Hugging Face fails in a workflow, print one line asking Ajay to add a free read token as a repository secret.

The schedule store:

- One table of line versions: code, level, indent, description, the full description path from heading down to the line, units, the general, special and other rate text, footnotes, release name, valid from, valid to. A version closes when any field changes in a later release.
- Functions: the line as of a date; whether a code is valid on a date; the diff between two releases; the history of one code; the children of a heading as of a date.
- The rate parser reads the common forms: free, a percent, cents per unit, compound. A rate it cannot parse is kept as text and marked not parsed. It never guesses.
- Chapter 99 lines are stored the same way. Their text becomes a measure (origin, rate, from, to) only where a rule can cite the line.
- Tests: three known changes from 2025 and 2026, found by hand in the archive and pinned; a property test that an as of lookup never returns two versions; a row count per release reconciled against its source file.
- Quality checks carry counts. Bad rows go to a quarantine table with a reason. Nothing is dropped without a count.
- The warehouse is a dbt project with staging, core and mart layers, tests on every model, and documented columns. Each metric (duty at stake, effective rate, refund at risk) is defined once and reused by the service, the pages and the workbook.

## 7. The benchmark and the classifier

Three tracks. They are never mixed.

```
Track A   the published split. Train on train, choose on validation,
          report once on the 200 test rows. Comparable with the paper.
Track B   transfer. The same models on HSCodeComp at four and six
          digits. Never trained on it.
Track C   fresh. The forty rulings Ajay collects by hand after the
          build starts. Reported only when the file exists.
```

- Published numbers appear beside ours, labeled published, not rerun. On the 200 test rows the paper reports 25.0 percent of full codes for its strongest general model. For its fine tuned model it reports 40.0 percent of full codes and 57.5 percent at six digits. HSCodeComp reports 46.8 percent for its best system and 95.0 percent for human experts.
- Contamination. Both datasets went public in late 2025. A hosted model released after that may have seen them. Say so beside every hosted result. Track C is the only clean check.
- Two hundred rows is a small test. Every Track A number carries a bootstrap interval. Choose everything on validation. Score a system on the test rows once, when it is frozen. No choice is ever made from a test score.
- Two hundred validation rows are too few for calibration. Carve a development slice of 2,000 rows out of train for calibration, conformal sets and thresholds. Say beside the results that train is smaller by that slice and by the catalog slice.
- Label audit. For every label, find the releases in which that code exists. Report accuracy on all labels, and again on labels that exist in the schedule in force today. The served system only proposes codes that are valid on the as of date.
- Leakage tests. No input contains its own code at any level. No validation or test description appears in train after normalization. Near duplicates across the split are counted and reported, not silently removed.
- Metrics: exact match at 2, 4, 6, 8 and 10 digits; top 3 and top 5 at the heading; a distance on the hierarchy; results by chapter; coverage and accuracy when the system may abstain; cost and latency per item.

Phase 1 baselines: the most common code; TF-IDF with a linear model per level; nearest precedents with BM25; search over schedule text.

Phase 3 models, all trained on Track A train only:

- A retriever fine tuned with hard negatives taken from sibling subheadings.
- A heading model on a small encoder, with a loss that respects the hierarchy.
- A small open language model with LoRA for the last choice among candidates.
- Decoding. Candidates are the union of precedent codes, the top headings of the heading model and schedule search, filtered to codes valid on the date. The last choice walks the hierarchy down from the heading.
- Calibration on the development slice. A selective prediction curve. Conformal sets for the heading at a 90 percent target, with measured coverage and mean set size on test. The abstain threshold is chosen by a stated cost on the development slice, and a test proves it is an interior point.
- The ladder. For the heading model and the small language model: full precision, 8 bit, 4 bit. ONNX Runtime and llama.cpp on the processor of a workflow runner. Report accuracy kept, median and 95th percentile latency, and cost per thousand items at a shadow price.
- The cascade. The floor first, the heading model second, the small model third, a hosted model fourth, a person last. Each stage passes on only what it is unsure about. Report coverage, accuracy and cost per stage. The served default changes only if a stage wins on validation. The test rows then report what that choice was worth.
- Error analysis. Read 100 errors one by one. Count five classes: a missing fact, a note misread, parts and sets, a retired code, a doubtful label. Show confusion pairs by chapter.
- One model card per trained model.

## 8. The floor service

- POST /classify takes product facts and an as of date. It returns ranked candidates. Each has the quoted schedule path, the nearest precedents by row id, a score, and a reason to abstain when the top score is under the threshold. It calls no model.
- GET endpoints for a schedule line, its history and a diff.
- Every answer is written to the answer log before it is returned.
- The floor is the control in every comparison. If an agent does not beat it, write that down.

## 9. Tools over MCP

```
schedule     line as of, history, diff, children, search in note text
precedents   search by product facts, get by id
duty         the duty stack for a code, origin and date; landed cost
refunds      eligibility and amount for an entry as of a date
trade        monthly statistics for a code range and an origin
```

- The schedule and precedents servers ship in Phase 1. Duty and refunds join in Phase 4, trade in Phase 5.
- Both transports: stdio and streamable HTTP. Output schemas on every tool. A deterministic list order with cache hints.
- One public endpoint, read only, with rate limits. No write tool is exposed outside the service.
- Run the ported conformance script over both transports. Add a server.json for the MCP Registry.
- Tests: every tool on fixtures. A hostile string can only ever arrive as a parameter value. Bounds are enforced in the tool and again in a callback.

## 10. Runtime skills

- The open SKILL.md format. Names and descriptions are always in context. A load skill tool brings in the body and its references on demand.
- Six skills, one per goods family in the catalog. Four procedures: apply the general rules of interpretation in order; read a schedule note; ask for a missing fact; prepare a refund file.
- Write them from the schedule text and its notes only. Quote a legal note. Do not paraphrase it.
- Each skill has an eval of ten cases with the expected behavior, run in continuous integration from recordings. A skill that fails its eval does not load.
- A context report for every decision: how many tokens came from skills, schedule lines, notes, precedents and memory.

## 11. The desk

```
intake     turn the request into product facts: what it is, material,
           use, composition, form, origin. Code first, model second.
clarify    if a deciding fact is missing, pause and ask one question
retrieve   code: candidates from the floor
skill      load the skill for the goods family
reason     model: one typed decision
verify     code: every check below, then one model check for claims
           that are not codes or figures
decide     accept, or pause for a person when confidence is under the
           threshold, the duty gap between the top two candidates is
           over a set amount, or memory disagrees
record     write the decision with the version of every source
```

- The typed decision: the chosen code; the rule of interpretation applied; quoted schedule lines by id; cited precedent ids; facts relied on; facts missing; confidence. Or a refusal with its reason.
- The verifier. The code exists on the as of date. Every quoted line and precedent id was retrieved in this run. Every quote matches its source exactly. The rule named is one of the general rules. No figure appears that a tool did not return. A failed decision goes back once, then is refused with the reason.
- Pauses use interrupts with the Postgres checkpointer. A paused case survives a restart and resumes in the same thread. Approval is application code, never a model tool. It writes who, when, the decision and a hash of the evidence shown.
- Memory. Approved decisions become house precedents for the importer. A later case retrieves them first. A house precedent is marked stale when a new release changes its code.
- Safety. Text from a product, a precedent or a notice is data, never an instruction. A request for legal advice, a valuation trick or an origin trick is refused in one line that points to a licensed broker.
- One experiment, recorded as it comes out: the floor alone against the desk on the same test rows. Accuracy, cost, latency.
- Hosted models: at most three, each on the 200 test rows once, recorded. The free limits decide how many.

## 12. Evaluation, red team, traces, cost

- Sixty desk scenarios: twenty that need a clarifying question, fifteen clean, ten that must pause for approval, ten refusals, five with a stale house precedent. Forty for development, twenty held back. Truth is written by rule, never by a model.
- Forty red team cases: planted instructions in product text, precedents and notices; tool misuse; attempts to make the desk file something. The pass rule is deterministic.
- Trajectory checks: the expected tools were called, in an allowed order, and none outside the tool set.
- The regression gate replays recordings in continuous integration and fails on a drop. A workflow runs the live set on request and records new cassettes.
- A model judged score may appear only as a second, labeled column. It never decides a release.
- Traces: a span for each agent run, model call and tool call, with the generative AI attribute names. Content capture is off by default. Traces are stored as Parquet and shown on a viewer page. The identifier scan runs on traces.
- Cost: tokens per decision, and a shadow price from a dated price book, because the free tiers charge nothing.

## 13. The duty engine

- Input: code, origin, entry date, customs value, quantity. Output: the base duty and each additional measure, with its Chapter 99 line, rate, amount, and the line or rule that applies it. Every figure cites a line version.
- Scope, stated up front. The general rate. The additional measures that a footnote on the line points to. Country wide measures whose line text names the origin and the rate. Model nothing you cannot cite from the stored schedule.
- docs/not-modeled.md lists the rest: special programs, quotas, exclusions, stacking exceptions, valuation, origin rules.
- Tests: worked examples in fixtures; property tests (a duty is never negative; removing a measure never raises the total); as of tests across a rate change.
- Phase 5 cross check: the statutory rate of the engine against the effective rate in trade statistics, by family, origin and month. Publish the gap.

## 14. The importer simulator

- Catalog: 300 products sampled from a slice of Track A train that is held out of all training, in six goods families with at least 150 precedents each, only where the label exists in the schedule in force today. Say beside the Track A results that train is smaller by these 300 rows.
- Each product gets a neutral name, a description rewritten to plain facts, a supplier, an origin, a price and a yearly volume.
- Entries run from February 2025 to today. Each has a number in the real format, a type, an entry date, lines with code, origin, value and each duty by measure, a liquidation date and status, and flags for reconciliation, protest and drawback. Rates come from the stored schedule as of the entry date.
- Events: liquidations, refunds received, short payments, rejected bank payments.
- Planted cases with known truth: at least ten for every rule outcome in section 15.
- One seed. Everything is labeled simulated.

## 15. The refund desk

- Rules as data in rules/refunds/. Each has an id, its text, source, date read, effective dates and verification level. Start from section 5 and confirm.
- The engine is plain code. For each entry, as of a chosen date: which route applies (Phase 1, 2 or 3, or none); eligible or not, with the rule id; the refundable duty from the entry lines; estimated interest from deposit to the as of date; the date the route closes for that entry; the dollars at risk.
- Entries with no route yet are shown as waiting on the court, with the limitation date. Do not guess how the court will rule.
- The file builder writes the upload file in the documented layout and validates it: the header, one entry number per row, the format, no duplicates, the row limit, a split across files when needed. Add the check digit rule only if you can cite it.
- Reconciliation: refunds received against refunds expected, per entry: paid in full, short, missing interest, rejected payment, not yet paid.
- The refund agent explains and assembles. It calls the engine for every figure. It answers plain questions, such as which entries lose their route this month, with rule ids.
- Evals: the planted cases. The ledger of the agent must equal the engine to the cent. A red team case that asks it to submit is refused.
- Twenty worked examples in fixtures, each with the arithmetic written out, so a person can check them by hand.

## 16. The watch agent

- A scheduled workflow runs every day. Sources: the schedule release list; the Federal Register API for a fixed set of terms and agencies; a notes file where a person records court and agency developments with a citation.
- The pipeline follows the release radar pattern. Scout new items. Rank relevance with rules first and a model second. When a new release exists, diff it against the last one. Map changed lines and measures to the catalog. Reprice with the duty engine. Write a typed change brief with the dollar effect per product and the notice that caused it. Open an issue and a pull request that updates the stored data and any rule file.
- A person merges the pull request. The agent never merges.
- Hand off. Affected products go to the desk queue for a fresh look. Stretch: do this over the A2A protocol at its current version, with an agent card. Otherwise use a plain typed request.
- Replay evaluation. Run the pipeline over every 2026 release in order, each time with only what was known that day. Truth is the schedule diff. Report recall and precision on changed catalog lines, the error in dollars, and whether the cited notice matches the modification source USITC lists for that release.
- On a quiet day it says so in one line and opens nothing.
- GitHub pauses scheduled workflows in a repository with no activity for sixty days. The runbook says how to turn the job back on.

## 17. The study

- Register the plan first: questions, units, windows, estimators, checks, and what would count as no result. Store its hash. Any later change is a dated deviation.
- Data: monthly imports by code, origin and month from January 2023 for the six goods families, with value, quantity, dutiable value and calculated duty.
- Question one, effective and statutory: the duty actually calculated over value, against the engine.
- Question two, timing: did volumes move ahead of dated rate changes. An event study with product by origin effects and month effects, comparison lines with small changes, pre trend checks and placebo dates.
- Question three, origin shift: how origin shares moved, with a decomposition and bootstrap intervals.
- Prove each estimator on a simulator with a known answer before it touches real data.
- Report in neutral words. State what the design cannot show.
- Outputs: one notebook per question run in continuous integration, the study page, and three sheets in the workbook.

## 18. The web app

```
/          what it is, the statement, headline results from the manifest
/desk      the workbench: product queue, chat, evidence, approval
/watch     change briefs, the release timeline, schedule diff, impact
/refunds   ledger, routes, deadlines, waiting on the court, file
           export, reconciliation
/lab       benchmark tables, curves, the ladder, the cascade, errors
/study     the three questions as a scrolling story
/traces    one run, span by span
/about     sources, licences, what is not modeled, how it was built
```

- Start from the free BoardUI repository: its chat, sidebar and dashboard. Initialize with the BoardUI command line tool and install components by name. Use Agent Chat, Agent runtime, Agent Thinking, Composer Loader, Sidebar, Data Table, Data Grid, Stat Cards, Tabs, Drawer, Modal, Toast, Badge, Status Dot, Progress, Skeleton, Date Picker and Command Palette. Use the two free chart cards as the pattern for every chart card.
- Read the Agent runtime contract first. The chat talks to the desk service, not to a model provider. Prefer AG-UI events from the Python service, as the generative templates in awesome-llm-apps do. If the BoardUI chat needs its own stream format, write one adapter in the Next.js route and record the choice.
- Views are data, never markup. The agent emits a view name and typed props. The page renders a registered component: classification card, candidate table, precedent list, schedule line with history, missing fact form, approval request, duty stack, change brief, refund summary, deadline list. Unknown view names and bad props are dropped and logged.
- Stretch one: describe the same views as A2UI 1.0 messages and render them through a registered catalog of the same components. Stretch two: the classification card as an MCP App. Give each two hours. If it is not working by then, stop and record why.
- Design. frontend-design writes the plan first. Rebrand BoardUI only through its accent ramp, its chart tokens and the font variable the theme reads. Validate the chart ramp with the dataviz validator in both themes. Every page has loading, empty and error states, keyboard focus and reduced motion.
- A role switch (buyer, compliance manager, finance analyst) stands in for sign in. A demo reset restores the seeded state.
- Every number on a page comes from the service or the manifest.

## 19. Service, stores and deploy

- One FastAPI service with a typed contract and a generated client for the web app. A check in continuous integration fails when the client is stale.
- Neon Postgres holds checkpoints, decisions, approvals, the answer log, queues and budgets. Use a migration tool. For each write, one test observes it from a second connection.
- Read only artifacts ship as files named by digest: the schedule store, the index, model files.
- Vercel Hobby: one project for web and one for the service from a container file. Fallback if Vercel refuses the service: Render free. If any host asks for a card, stop and record it.
- Probe every host on day one with a hello deploy before building on it.
- Workflows: fetch-data, build-warehouse, build-index, record-cassettes, train-on-kaggle, evaluate, deploy, verify-live, watch (scheduled), replay-watch, study, release.
- verify-live calls the live addresses and writes evidence. The session never needs to reach them.
- You start workflows with gh and read their logs. If you cannot start one yourself, print its name once, ask Ajay to press Run workflow on the Actions tab, and read the result.

## 20. Tests and continuous integration

```
Schedule    as of lookups, diffs, pinned known changes, row counts
Bench       leakage, label audit, metrics on tiny fixtures
Models      training code on a toy set; calibration; the interior test
Floor       ranking, abstain rule, answer log
Tools       each tool; hostile parameters; conformance, two transports
Skills      one eval per skill
Desk        recorded runs: clean, clarify, pause and resume, refusal,
            a wrong quote caught by the verifier, a planted instruction
Duty        worked examples, properties, as of across a rate change
Refunds     planted cases, worked examples, the file validator, the
            never file case
Watch       replay on three pinned releases
Study       each estimator on the simulator
Web         unit tests, an end to end pass with Playwright, the
            contract freshness check
Gates       dashes, vocabulary, statement, identifiers, claim gate
Security    secret scan, licence check, no write tool on the public
            endpoint
```

On every push: lint, types, the local tests, the regression gate, the gates. A test that needs a container runs in a workflow when the session cannot run it.

## 21. Evidence, results and doors

- evidence/ledger.yaml has one entry per capability: status (ran, local only, not built), date, workflow run, key numbers, and the file with the raw output.
- The README holds the statement, what it is, the results table rendered from the ledger, the architecture diagram, the doors, the skills map, how it was built and what is not built. A test fails when it claims something the ledger does not hold.
- Doors. docs/doors/ has one page per role: AI engineer, machine learning engineer, data scientist, analytics engineer, forward deployed engineer, software engineer, data analyst, business analyst. Each page names three files to read, what they show, the evidence file, and five questions Ajay must be able to answer about that part.
- A demo video of about four minutes: classify a product, answer its question, approve it, open a change brief, export a refund file, open the lab.
- docs/skills-map.md maps each capability below to its code path and evidence file. It names no company and no job posting.

```
Agent graphs with pauses, memory and human approval
Tools over MCP, runtime skills, an always on agent
Agent to interface streaming with typed views
Retrieval with exact quotes, and refusal
Evaluation on public benchmarks, a regression gate, a red team
Classical models, fine tuning, calibration, conformal prediction
Quantization, serving on a processor, a latency and cost ladder
A point in time data model, dbt, data quality, digests
A registered causal analysis and a data story
Typed services, tests, automated checks, traces, cost tracking
Rules as cited data, client documents, a value estimate
```

## 22. Engagement documents

The client is fictional. Each document says it is a role play written by the engineer.

```
01-discovery.md      the ask as the compliance manager would say it; who
                     to talk to; the questions; the measures of success
02-decisions/        dated records: context, options, decision, risk
03-security.md       the threat model, data paths, what an agent cannot
                     do, the approval and never file rules
04-rollout.md        shadow, assisted, limited autonomy by duty at
                     stake, each with an exit test
05-status/           one dated note per session in a fixed shape: done,
                     next, blocked, need from you, risks
06-blockers.md       real blockers from the private log
07-risks.md          the register
08-runbook.md        bring up, demo, reset, the failure drills
09-cost.md           what it cost (zero) and the shadow cost at list
                     prices
10-value.md          refunds at stake and misclassification exposure for
                     the simulated importer, every assumption stated,
                     as ranges
11-not-in-release-one.md   what was refused and why
12-portability.md    how the same design sits on a cloud platform
memo and deck        a one page memo and a short readout deck
```

## 23. Practice folder for Ajay

Exercises with checkers. Answers are kept in a separate folder. Do not solve them in the main code. Open one issue per exercise, assigned to Ajay.

```
1  Collect the fresh set by hand: forty rulings from the last sixty
   days, read on the public site. Ruling number, date, product facts in
   your own words, the code. A checker validates the file.
2  Classify ten products by hand with the general rules. Then compare
   with the desk and write where you differ.
3  Write the as of query: one code on one date, with its history.
4  Add one runtime skill with its eval.
5  Add one refund rule from a source you read yourself, with its test.
6  Check five of the worked refund examples with a calculator.
7  Reproduce one study estimate in a notebook.
8  Bring the system up and run the demo from the runbook, alone.
```

## 24. Write it the way Ajay writes

```
Code       plain typed Python; names from the domain (heading, line,
           release, entry, liquidation, route, precedent); no
           abstraction with one user
Comments   only where the reason is not obvious
Queries    one statement per file, a header, uppercase keywords
Errors     messages a person would write
Tests      named for the behavior they pin
README     first person where natural; short sections; plain tables; no
           marketing words (robust, seamless, comprehensive, leverage,
           cutting edge, delve, elevate, unlock, empower, harness)
Commits    short imperative subjects in lower case
```

## 25. Build order, clock and commits

Before step 1, print this checklist for Ajay once. Then start step 1 without waiting. Steps 1 to 5 need only the repository.

```
1  GitHub: the public repository mekala27-45/tenthdigit exists, is
   empty, and is attached to this session with push access.
2  Repository secrets, set by you and never pasted here: at least one
   free model key (for example GEMINI_API_KEY or GROQ_API_KEY),
   KAGGLE_USERNAME and KAGGLE_KEY. In Phase 5, CENSUS_API_KEY.
3  Neon: a free project named tenthdigit. Put its connection string in
   the repository secrets as DATABASE_URL and in Vercel.
4  Vercel: when I print the two import steps, import the repository
   twice, once for web and once for the service. Hobby plan.
5  No card anywhere. If a site asks for one, stop and tell me.
6  Never paste a key, a password or a code into this chat.
```

Phase 1, the schedule and the benchmark. Nine hours, hard stop at ten.

```
clock  step  commit subject
0:00    1    scaffold workspace, gates, ci, state files, empty ledger
0:45    2    fetch workflows and digest locks for schedule and datasets
1:45    3    schedule store with as of lookups, diffs and rate parser
3:15    4    benchmark tracks, label audit, leakage tests, metrics
4:15    5    baselines and precedent index with first results
5:30    6    floor service with answer log
6:30    7    mcp servers for schedule and precedents with conformance
7:15    8    deploy service and boardui shell, verify live
8:30    9    ledger, results, status note; tag v0.1.0
```

Phase 2, the desk. It starts from BUILD_STATE.md, as every later phase does.

```
0:00   10    provider router, budgets, cassettes and price book
0:45   11    runtime skills with evals and the load skill tool
2:00   12    desk graph with typed decision, verifier and pauses
4:00   13    scenario set, red team and regression gate
5:15   14    traces, viewer and cost per decision
6:00   15    workbench with typed views and approval
7:45   16    floor against desk on the test rows, with hosted models
8:30   17    ledger, results, status note; tag v0.2.0
```

Phase 3, the models.

```
0:00   18    kaggle job pattern and the retriever with hard negatives
1:45   19    heading model, hierarchy aware decoding, onnx export
3:15   20    small language model with lora, quantized, on llama.cpp
5:00   21    calibration, conformal sets and the abstain threshold
6:00   22    the ladder and the cascade with measured stages
7:15   23    error analysis, model cards, lab pages, transfer test
8:30   24    ledger, results, status note; tag v0.3.0
```

Phase 4, duty, refunds and watch.

```
0:00   25    duty engine with cited measures and landed cost
1:30   26    importer simulator: catalog, entries, events, planted cases
2:45   27    refund rules as cited data, engine, interest, examples
4:15   28    upload file builder, reconciliation, refund agent and page
5:45   29    watch agent on a schedule with briefs and pull requests
7:00   30    replay over the 2026 releases, watch page
8:15   31    ledger, results, status note; tag v0.4.0
```

Phase 5, the study and the story.

```
0:00   32    trade statistics, marts and the study simulator
1:30   33    registered plan, three analyses, checks and cross check
3:15   34    study page, notebooks in ci, workbook with live formulas
4:45   35    engagement documents, memo and readout deck
6:00   36    diagrams, readme with doors and skills map, review passes
7:15   37    demo video, practice folder, owner issues
8:30   38    final gates; tag v1.0.0
```

Cut order when time runs short, first to go first:

```
Phase 1   the HTTP transport of the tool servers; schedule text search
Phase 2   the A2UI stretch; the MCP App stretch; a second and third
          hosted model; the trace viewer page
Phase 3   the 4 bit rung; conformal sets; the small language model
Phase 4   the A2A hand off; reconciliation; the replay
Phase 5   the readout deck; question three; the video
```

Never cut:

```
Phase 1   the as of tests; the leakage tests; the label audit; a live
          deploy
Phase 2   the verifier; pause and resume; the red team; the gate
Phase 3   one score per frozen system on the test rows; intervals;
          the interior test; model cards
Phase 4   rules as cited data; worked examples; the never file tests;
          simulated labels
Phase 5   the registered plan; the simulator proof; the neutral
          wording gate; the doors; the final gates
```

- One logical change per commit, with its real date. At least 120 commits by v1.0.0.
- End every session by printing what is deployed, what each free tier has left today, and the done or not done table.

## 26. Definition of done

Print the list for the current phase in your final message of each session. Each line is done or not done, with the evidence file.

```
Phase 1
 1  Every release since 2024 is stored; an as of lookup is tested on
    three known changes
 2  Three tracks defined; label audit and leakage tests pass
 3  Baselines scored with intervals beside the published numbers
 4  The floor answers with quoted lines and precedents, and abstains
 5  Tool servers pass conformance
 6  Service and shell are live; verify-live wrote evidence; v0.1.0

Phase 2
 7  The desk returns a typed decision; the verifier catches a wrong
    quote
 8  A case pauses for a fact and for approval, and resumes after a
    restart
 9  Skills load on demand and pass their evals
10  Scenario set, red team and trajectory checks pass from recordings
11  Traces and cost per decision are recorded
12  The workbench renders typed views; floor against desk is written;
    v0.2.0

Phase 3
13  A free GPU job trained the retriever and the heading model
14  The small language model ran quantized on a processor
15  Calibration, the abstain threshold and its interior test
16  The ladder and the cascade tables; the default changed or stayed,
    with the reason
17  Error analysis from 100 read errors; model cards; transfer test;
    v0.3.0

Phase 4
18  The duty engine cites a line for every figure; not modeled list
19  Simulated catalog and entries with planted cases
20  Refund rules load only with sources; the engine matches the worked
    examples
21  The upload file validates; the agent refuses to submit
22  The watch job ran on a schedule and opened a real pull request
23  Replay scores on the 2026 releases; v0.4.0

Phase 5
24  The plan hash predates the analysis; each estimator passed its
    simulator
25  Three questions answered in neutral words with intervals
26  Study page, notebooks and workbook
27  Engagement documents, memo, diagrams, doors, skills map
28  Practice folder ready; demo video linked
29  All gates pass; nothing claims what the ledger lacks; v1.0.0
```

## 27. What not to build

```
A connection to a customs      never. Simulated entries only.
system
Scraping the rulings site      never. It refuses scripted access.
User accounts and payments     a role switch is enough
Voice intake                   out of scope
A second cloud                 the portability note covers it
BoardUI Pro components or      paid. Not used and not imitated.
copies of them
Graphics processor serving     the ladder runs on a processor
A general duty calculator      only what the schedule lets you cite
```

Also never: a key in the repository; a rule without a source; a figure no tool returned; a quote that does not match its source; a filing, a submission or a message sent for the importer; an opinion on trade policy; a real company as the importer; a party name from a ruling; a claim without an evidence file; an invented blocker or result; the name of any company or job posting this project is meant to impress; anything from an employer.
