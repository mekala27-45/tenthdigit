> Tenthdigit is a personal project. It uses public data and a simulated importer. It is not customs or legal advice. A licensed customs broker decides a classification. No employer data, code or name is used here.

# Cost

A role play written by the engineer for a fictional client, Larkfield Home Supply.

## What it cost

Nothing. Every service is on a free tier and no card is on file anywhere. If a host asks for a card,
that path stops and the fallback is used.

| Part | Where it runs | What it cost |
|---|---|---|
| Fetches, builds, evaluations, the watch and the study | GitHub Actions on a public repository | Nothing |
| Data and model files | GitHub release assets | Nothing |
| The desk's reasoning | The floor, which calls no model | Nothing |
| Hosted models | Free tiers behind the provider router, with a daily budget per provider | Nothing; no hosted call has been made yet |
| The web app and the service | Vercel Hobby, when deployed | Nothing; not deployed yet |
| The database | Neon free tier, when created | Nothing; SQLite on disk until then |

## The shadow cost

The free tiers charge nothing, so the cost of a decision is a shadow price: what the same tokens
would cost at the provider's paid list price on the day of the run. Every desk record carries its
model calls, its tokens and its shadow price from the price book below. The demo decisions cost
nothing, because the floor answered every one.

| Provider | Model | Input per million | Output per million | Read on | Read from |
|---|---|---|---|---|---|
| gemini | gemini-2.5-flash-lite | 0.10 | 0.40 | 2026-12-11 | primary |
| gemini | gemini-3.1-flash-lite | 0.25 | 1.50 | 2026-12-11 | primary |
| groq | openai/gpt-oss-120b | 0.15 | 0.60 | 2026-12-11 | secondary |
| groq | openai/gpt-oss-20b | 0.075 | 0.30 | 2026-12-11 | secondary |

Prices are US dollars per one million tokens. Primary means the provider's own page was read;
secondary means a third party page. A model with no entry has no shadow price, and the cost report
says so instead of guessing.

## What would change the cost

- A hosted model on the desk. The shadow price per decision is tokens in and out times the dated
  price. It is recorded per call, so it can be read per decision, per day and per goods family.
- A paid tier. Leaving a free tier needs the client's approval and a card on the client's own
  account. The router's daily budgets stay in place either way.
- Training on a graphics processor. The ladder runs on a processor, and the fine tuning is planned for
  Kaggle's free sessions.
