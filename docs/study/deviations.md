# Deviations from the registered plan

Each entry is dated and names the plan digest that holds after it. The plan text itself is not
edited for these entries, so the digest stays the one registered.

## 2026-12-11 statutory rates start in January 2024

The plan reads statutory rates from the duty engine for every month from January 2023. The stored
schedule starts with the 2024 basic edition, in force from 29 December 2023, so the engine has no
rate for a month of 2023. Found while building the marts, before any trade statistic was fetched.

- Question one runs on months from January 2024.
- Question two builds its balanced panel on months from January 2024, so an event needs a date in
  July 2024 or later to have all six leads.
- Question three needs no rate and keeps calendar 2023 as its first period.
- A cell in 2023 is counted under "month before the first stored release" in results/study/marts.json.

digest: 584858461ecfc6b1894c9fa3c3f5ace7d19168416a5f3d7d574f2ff1ef44f4c9
