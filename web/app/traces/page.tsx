import { traces } from "@/lib/data";

// One desk run, span by span, from the Parquet spans of the demo. Times are wall time on the machine
// that ran it. The bars are drawn per turn: a case resumed after a pause starts a second turn in the
// same trace, and the gap between turns is the time it waited.
export default function Traces() {
  const data = traces();
  return (
    <article className="flex flex-col gap-10">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Traces</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Each desk run is one trace: an agent span per turn, a span for each tool call, the reasoner and the
          verifier. The cases are synthetic and run on fixture rows. The floor answers them, so no model is
          called and no tokens are spent. Spans carry no product or decision text.
        </p>
        <p className="text-caption-1-regular text-text-secondary">Source: {data.source}</p>
      </header>

      {data.traces.map((t) => {
        const id = `trace-${t.trace_id}`;
        return (
          <section key={t.trace_id} aria-labelledby={id} className="flex flex-col gap-3">
            <h2 id={id} className="text-title-3-semibold">
              {t.case}
              <span className="ms-3 text-body-regular text-text-secondary">
                {t.status}, turns: {t.turns}
              </span>
            </h2>
            <div
              role="region"
              aria-labelledby={id}
              tabIndex={0}
              className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
            >
              <table className="w-full min-w-[40rem] text-body-regular">
                <caption className="sr-only">
                  The spans of this run in start order, with their start and duration in milliseconds
                </caption>
                <thead>
                  <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
                    <th scope="col" className="py-2 pe-4 text-start">
                      Span
                    </th>
                    <th scope="col" className="py-2 pe-4 text-end">
                      Start, ms
                    </th>
                    <th scope="col" className="py-2 pe-4 text-end">
                      Took, ms
                    </th>
                    <th scope="col" className="w-1/4 py-2 pe-4 text-start">
                      <span className="sr-only">Timeline</span>
                    </th>
                    <th scope="col" className="py-2 text-start">
                      Details
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {t.spans.map((s, i) => (
                    <tr key={`${t.trace_id}-${i}`} className="border-b border-separator-border align-top">
                      <th
                        scope="row"
                        className="py-2 pe-4 text-start font-normal"
                        style={{ paddingInlineStart: `${s.depth * 1.25}rem` }}
                      >
                        <span className={s.status === "error" ? "text-text-secondary" : "text-text-primary"}>
                          {s.name}
                        </span>
                        {s.status === "error" ? <span className="text-text-secondary"> (unavailable)</span> : null}
                      </th>
                      <td className="py-2 pe-4 text-end tabular-nums">{s.start_ms}</td>
                      <td className="py-2 pe-4 text-end tabular-nums">{s.duration_ms}</td>
                      <td className="py-2 pe-4" aria-hidden="true">
                        <div className="relative h-2 w-full rounded-sm bg-background-secondary-default">
                          <div
                            className="absolute top-0 h-2 rounded-sm bg-accent-600"
                            style={{ insetInlineStart: `${s.start_fraction * 100}%`, width: `${s.width_fraction * 100}%` }}
                          />
                        </div>
                      </td>
                      <td className="py-2 text-caption-1-regular text-text-secondary">
                        {Object.entries(s.details)
                          .filter(([k]) => k !== "operation")
                          .map(([k, val]) => `${k}: ${val}`)
                          .join("; ")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        );
      })}
    </article>
  );
}
