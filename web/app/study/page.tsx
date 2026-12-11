import { study, type SimRow } from "@/lib/data";

// The study: the registered plan and the proof of each estimator on simulated data with a known
// answer. Every figure below comes from results/study; this page types none.

const REPO = "https://github.com/mekala27-45/tenthdigit/blob/main";

function Verdict({ passes }: { passes: boolean }) {
  return (
    <span
      className={
        passes
          ? "text-caption-1-semibold text-state-success-text"
          : "text-caption-1-semibold text-text-error-primary"
      }
    >
      {passes ? "passes" : "fails"}
    </span>
  );
}

function Rows({
  id,
  caption,
  rows,
}: {
  id: string;
  caption: string;
  rows: SimRow[];
}) {
  return (
    <div
      role="region"
      aria-labelledby={id}
      tabIndex={0}
      className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
    >
      <table className="w-full min-w-[36rem] text-body-regular">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
            <th scope="col" className="py-2 pe-4 text-start">
              Estimate
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Truth
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Mean estimate
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Interval holds the truth
            </th>
            <th scope="col" className="py-2 text-start">
              Within the bounds
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.name} className="border-b border-separator-border">
              <th scope="row" className="py-2 pe-4 text-start font-normal">
                {r.name}
              </th>
              <td className="py-2 pe-4 text-end tabular-nums">{r.truth}</td>
              <td className="py-2 pe-4 text-end tabular-nums">{r.mean}</td>
              <td className="py-2 pe-4 text-end tabular-nums">
                {r.coverage_pct} percent
              </td>
              <td className="py-2">
                {r.bias_ok && r.cover_ok
                  ? "yes"
                  : r.bias_ok
                    ? "the interval misses the coverage bound"
                    : "the mean misses the bias bound"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function StudyPage() {
  const { plan, simulator: sim, criteria: c } = study();
  const between = sim.origin_shift.between_interval_from;
  return (
    <article className="flex flex-col gap-10">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Study</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          A registered study of imports in the six goods families of the
          simulated catalog. It asks how far the duty paid sits from the
          statutory rate, whether volumes moved ahead of dated rate changes, and
          how the share of each origin shifted inside lines and across them. It
          describes and takes no position on any tariff.
        </p>
      </header>

      <section aria-labelledby="plan" className="flex flex-col gap-3">
        <h2 id="plan" className="text-title-3-semibold">
          The plan came first
        </h2>
        <p className="max-w-prose text-body-regular">
          The{" "}
          <a
            href={`${REPO}/${plan.plan}`}
            className="text-text-link underline-offset-2 hover:underline focus-visible:rounded-sm focus-visible:ring-2 focus-visible:ring-border-focus-ring focus-visible:outline-none"
          >
            plan
          </a>{" "}
          was registered on {plan.registered}, before any trade statistic was
          fetched. The study code refuses to run if the plan has changed and no
          dated deviation names the new digest.
        </p>
        <p className="max-w-prose break-all font-mono text-caption-1-regular text-text-secondary">
          SHA-256 {plan.sha256}
        </p>
      </section>

      <section aria-labelledby="proof" className="flex flex-col gap-4">
        <h2 id="proof" className="text-title-3-semibold">
          Each estimator on simulated data with a known answer
        </h2>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Every number in this section is simulated. Each estimator ran on{" "}
          {sim.replications} data sets drawn with a fixed seed. It passes when
          the mean estimate is within {c.bias_pct} percent of the truth, or
          within {c.absolute} where the truth is a share or zero, and its
          interval holds the truth in {c.cover_low_pct} to {c.cover_high_pct}{" "}
          percent of the data sets.
        </p>

        <div className="flex flex-col gap-3">
          <h3 id="gap" className="text-headline-semibold">
            Effective and statutory rate <Verdict passes={sim.gap.passes} />
          </h3>
          <Rows
            id="gap"
            caption="The value weighted gap between the effective and the statutory rate"
            rows={sim.gap.rows}
          />
        </div>

        <div className="flex flex-col gap-3">
          <h3 id="timing" className="text-headline-semibold">
            Timing around dated changes <Verdict passes={sim.timing.passes} />
          </h3>
          <p className="max-w-prose text-body-regular text-text-secondary">
            Months are counted from the change. The placebo moves each date a
            year earlier and excluded zero in{" "}
            {sim.timing.placebo_excludes_zero_pct} percent of the data sets,
            against at most {c.placebo_max_pct} percent. The pre trend test
            rejected in {sim.timing.pre_trend_rejects_without_pct} percent with
            no trend, against at most {c.size_max_pct} percent, and in{" "}
            {sim.timing.pre_trend_rejects_planted_pct} percent with one planted,
            against at least {c.power_min_pct} percent.
          </p>
          <Rows
            id="timing"
            caption="The event study estimate at each month around the change"
            rows={sim.timing.rows}
          />
        </div>

        <div className="flex flex-col gap-3">
          <h3 id="shift" className="text-headline-semibold">
            Origin shift <Verdict passes={sim.origin_shift.passes} />
          </h3>
          <p className="max-w-prose text-body-regular text-text-secondary">
            The six families run from a few dozen lines to under two hundred, so
            the shift ran at {c.sizes.slice(0, -1).join(", ")} and{" "}
            {c.sizes[c.sizes.length - 1]} lines.{" "}
            {between === null
              ? "The between part never covered as the plan asks, so it is reported with no interval."
              : `The between part covered as the plan asks from ${between} lines, so a smaller family gets that part with no interval.`}
          </p>
          <Rows
            id="shift"
            caption="The change in an origin's share and its within and between parts, at three family sizes"
            rows={sim.origin_shift.rows}
          />
        </div>
      </section>

      <section aria-labelledby="next" className="flex flex-col gap-3">
        <h2 id="next" className="text-title-3-semibold">
          What comes next, and what the design cannot show
        </h2>
        <p className="max-w-prose text-body-regular">
          The three analyses run on Census trade statistics once they are
          fetched. They will not show why a volume moved, how firms behaved, or
          what buyers paid, since the data are national totals by line, origin
          and month.
        </p>
      </section>
    </article>
  );
}
