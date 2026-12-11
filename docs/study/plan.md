# Study plan

Registered on 2026-12-11, before any trade statistic was fetched. Its SHA-256 is stored in
results/study/plan.json. A change after that date is a dated deviation in docs/study/deviations.md,
with the new digest and the reason; the old text stays in the history of the repository.

The study describes. It takes no position on any tariff and reports in neutral words.

## Data

- Source: the Census international trade API, monthly imports by ten digit tariff code, country of
  origin and month, for the six goods families of the simulated catalog. It needs a free key, held as
  the repository secret CENSUS_API_KEY.
- Window: January 2023 to the latest month published when the fetch runs.
- Fields: general imports value, consumption value, dutiable value, calculated duty and first
  quantity. The field names are confirmed against the variable list of the API before the fetch; a
  difference is a deviation.
- Statutory rates come from the duty engine as of the first day of each month, for the line and the
  origin.
- Lines with suppressed or zero value in every month are dropped and counted.

## Units

- A cell is one line, one origin and one month.
- A unit for the panel is one line and one origin.
- Families are the six goods families named by chapter in the simulator.

## Question one, effective and statutory

- Measure: the effective rate is calculated duty over dutiable value. The gap is the effective rate
  less the statutory rate the engine gives for the same cell.
- Estimator: the gap weighted by dutiable value, overall and by family and quarter.
- Interval: 95 percent, from 1,000 bootstrap draws of units.
- Check: the same figure with consumption value in place of dutiable value.
- No result: an interval that holds zero is reported as no measured gap.

## Question two, timing

- Event: a dated change in the statutory rate of a unit of at least five points.
- Comparison units: units whose rate moved by less than one point over the window.
- Estimator: a regression of log quantity on event time dummies from six months before to six months
  after, with unit effects and month effects, on a balanced panel. Months more than six before an
  event are the reference; months more than six after are pooled into the last lag.
- Anticipation is read on the leads from three months to one month before the event.
- Interval: 95 percent, from 500 bootstrap draws of units.
- Pre trend check: a joint Wald test that the leads from six to four months before are zero, with
  a jackknife covariance over units and a chi squared p value. With a bootstrap covariance the test
  rejected too often on simulated data sets with no trend before this plan was registered. A p
  value under 0.05 means the timing result is reported with that failure beside it.
- Placebo: the event dates of treated units moved twelve months earlier, inside months with no
  change. A treated unit left with fewer than six months before its moved date is dropped. The
  placebo is read on the lead one month before the moved date; an interval that excludes zero is
  reported beside the result.
- No result: anticipation leads whose intervals all hold zero are reported as no measured movement
  ahead of the change.

## Question three, origin shift

- Measure: for each family, the share of import value from each origin, in calendar 2023 and in the
  latest twelve months.
- Estimator: the change in share split into a within part, shares moving inside lines, and a between
  part, the mix of lines moving, with midpoint weights so the two parts add to the change.
- Interval: 95 percent, a jackknife over the lines of the family with a t quantile on one less than
  the number of lines. A family has between about thirty and two hundred lines, too few for a
  percentile bootstrap, which covered short on the simulator before this plan was registered.
- A part is reported with an interval only at family sizes where the simulator shows it covers in
  at least 88 percent of data sets. At a smaller size it is reported as a figure with no interval,
  and the reason is written beside it.
- No result: a within part whose interval holds zero is reported as no measured shift inside lines.

## Proof on a simulator

Each estimator runs first on simulated data with a known answer, before it reads a trade statistic.
Question three runs at family sizes of 35, 60 and 150 lines, which span the six families. Over 100
simulated data sets for each estimator and size:

- the mean estimate lies within ten percent of the true effect, or within 0.01 where the true effect
  is a share or is zero;
- the 95 percent interval holds the true value in between 88 and 99 percent of the data sets, for
  the gap, for each event time from six months before to six months after, and for the change and
  the within part at every size; the between part is held to the same bound size by size, under the
  rule in question three;
- the placebo interval excludes zero in at most 10 percent of the data sets;
- the pre trend test rejects in at most 10 percent of data sets with no pre trend, and in at least 80
  percent of data sets with one planted.

An estimator that fails any line does not touch real data until it is fixed and the fix is a
deviation.

## What the design cannot show

- Why a volume moved. The event study measures timing around dated changes, not the cause.
- Firm behavior. The data are national totals by line and origin.
- Effects on prices paid by buyers.
