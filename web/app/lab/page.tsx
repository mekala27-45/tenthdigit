import { format, manifest, v } from "@/lib/data";

export default function Lab() {
  const m = manifest();
  const done = m.tables["done.items"];
  return (
    <article className="flex flex-col gap-10">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Lab</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Benchmark results with their intervals. Track A, the published split, waits on the precedent dataset. Track B
          is the transfer test, never trained on.
        </p>
      </header>

      <section aria-labelledby="track-b" className="flex flex-col gap-3">
        <h2 id="track-b" className="text-title-3-semibold">
          Track B: schedule search, no model
        </h2>
        <div
          role="region"
          aria-labelledby="track-b"
          tabIndex={0}
          className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
        >
          <table className="w-full max-w-2xl text-body-regular">
            <caption className="pb-2 text-left text-caption-1-regular text-text-secondary">
              {v(m, "trackb.rows")} products. Intervals are percentile bootstrap at {v(m, "method.interval_level")}.
            </caption>
            <thead>
              <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
                <th scope="col" className="py-2 text-left">
                  Level
                </th>
                <th scope="col" className="py-2 text-right">
                  Exact match
                </th>
                <th scope="col" className="py-2 text-right">
                  Interval
                </th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {[
                ["Heading, four digits", "exact4"],
                ["Subheading, six digits", "exact6"],
              ].map(([label, key]) => (
                <tr key={key} className="border-b border-separator-border">
                  <th scope="row" className="py-2 text-left font-normal">
                    {label}
                  </th>
                  <td className="py-2 text-right">{v(m, `trackb.search.${key}.value`)}</td>
                  <td className="py-2 text-right text-text-secondary">
                    {v(m, `trackb.search.${key}.low`)} to {v(m, `trackb.search.${key}.high`)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="max-w-prose text-caption-1-regular text-text-secondary">
          Published for HSCodeComp, not rerun: {v(m, "published.hscodecomp.best_system")} for the best system and{" "}
          {v(m, "published.hscodecomp.experts")} for human experts, at the level the paper reports.
        </p>
      </section>

      <section aria-labelledby="done" className="flex flex-col gap-3">
        <h2 id="done" className="text-title-3-semibold">
          Definition of done
        </h2>
        <div
          role="region"
          aria-labelledby="done"
          tabIndex={0}
          className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
        >
          <table className="w-full min-w-[32rem] text-body-regular">
            <caption className="sr-only">Each item of the definition of done, its phase and whether it is done</caption>
            <thead>
              <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
                {["Item", "Phase", "Status", "What"].map((c) => (
                  <th key={c} scope="col" className="py-2 pr-4 text-left">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {done.rows.map((row) => (
                <tr key={String(row[0])} className="border-b border-separator-border align-top">
                  <td className="py-2 pr-4 tabular-nums">{format(row[0], "int")}</td>
                  <td className="py-2 pr-4 tabular-nums">{format(row[1], "int")}</td>
                  <td className={row[2] === "done" ? "py-2 pr-4 text-accent-700" : "py-2 pr-4 text-text-secondary"}>
                    {row[2]}
                  </td>
                  <td className="py-2">{row[3]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </article>
  );
}
