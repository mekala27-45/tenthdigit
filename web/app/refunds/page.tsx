import { dollars, refundDesk, type RefundDay } from "@/lib/data";

// The refund desk on the simulated book of Larkfield Home Supply, on the two days the run covers.
// Every figure and sentence below was written by the desk from the engine; this page types none.
const ROUTE: Record<string, string> = {
  phase_1: "Phase 1",
  phase_2: "Phase 2",
  phase_3: "Phase 3",
  waiting_on_court: "Waiting on the court",
  declared: "Refund or rejected payment on record",
  rejected_drawback: "Out: drawback claimed",
  rejected_entry_type: "Out: entry type not covered",
  rejected_no_ieepa_line: "Out: no IEEPA duty line",
  rejected_open_protest: "Out: open protest",
  rejected_reconciliation_filed: "Out: reconciliation already filed",
  none: "No route",
};

function Day({ day }: { day: RefundDay }) {
  const id = `day-${day.as_of}`;
  const routes = Object.entries(day.counts);
  return (
    <section aria-labelledby={id} className="flex flex-col gap-4">
      <h2 id={id} className="text-title-3-semibold">
        As of {day.as_of}
      </h2>
      <div
        role="region"
        aria-labelledby={id}
        tabIndex={0}
        className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
      >
        <table className="w-full min-w-[32rem] text-body-regular">
          <caption className="sr-only">
            Entries by route on {day.as_of}, with refundable duty where a route
            takes them
          </caption>
          <thead>
            <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
              <th scope="col" className="py-2 pe-4 text-start">
                Route
              </th>
              <th scope="col" className="py-2 pe-4 text-end">
                Entries
              </th>
              <th scope="col" className="py-2 text-end">
                Refundable duty
              </th>
            </tr>
          </thead>
          <tbody>
            {routes.map(([key, count]) => {
              const amount = day.ledger[`${key}.refundable`];
              return (
                <tr key={key} className="border-b border-separator-border">
                  <th scope="row" className="py-2 pe-4 text-start font-normal">
                    {ROUTE[key] ?? key}
                  </th>
                  <td className="py-2 pe-4 text-end tabular-nums">
                    {count.toLocaleString("en-US")}
                  </td>
                  <td className="py-2 text-end tabular-nums text-text-secondary">
                    {amount ? dollars(amount) : ""}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {day.ledger.interest ? (
        <p className="text-body-regular text-text-secondary">
          Estimated interest on the open routes: {dollars(day.ledger.interest)}.
        </p>
      ) : null}
      <dl className="flex flex-col gap-4">
        {day.answers
          .filter((a) => a.kind !== "ledger")
          .map((a) => (
            <div key={a.kind} className="flex flex-col gap-1">
              <dt className="text-body-semibold">{a.question}</dt>
              <dd className="text-body-regular">{a.text}</dd>
              <dd className="text-caption-1-regular text-text-secondary">
                Rules:{" "}
                {a.rules
                  .map((r) =>
                    a.secondary.includes(r) ? `${r} (secondary)` : r,
                  )
                  .join(", ")}
              </dd>
            </div>
          ))}
      </dl>
    </section>
  );
}

export default function Refunds() {
  const data = refundDesk();
  // One refusal line per reason, with the synthetic asks that drew it.
  const reasons = Object.entries(
    data.redteam.results
      .filter((r) => r.kind === "refused")
      .reduce<
        Record<string, string[]>
      >((acc, r) => ({ ...acc, [r.text]: [...(acc[r.text] ?? []), r.ask] }), {}),
  );
  return (
    <article className="flex flex-col gap-10">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Refunds</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          The refund desk reads a book of entries, routes each one by the cited
          CAPE rules and builds the upload file for a person to file. It never
          files. The importer is fictional and every entry below is simulated:{" "}
          {data.importer}. The ledger the desk gives equals the engine to the
          cent on every day checked: {data.ledger_equals_engine ? "yes" : "no"}.
        </p>
      </header>

      {data.days.map((d) => (
        <Day key={d.as_of} day={d} />
      ))}

      <section aria-labelledby="files" className="flex flex-col gap-2">
        <h2 id="files" className="text-title-3-semibold">
          Simulated upload files
        </h2>
        <ul className="flex flex-col gap-1 text-body-regular">
          {data.files.map((f) => (
            <li key={f.name}>
              <a
                href={`/data/refund-files/${f.name}`}
                download
                className="text-text-link underline-offset-2 hover:underline focus-visible:rounded-sm focus-visible:ring-2 focus-visible:ring-border-focus-ring focus-visible:outline-none"
              >
                {f.name}
              </a>
              : header {f.header}, {f.rows.toLocaleString("en-US")} entries.
              Validated, not filed. Simulated entry numbers.
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="redteam" className="flex flex-col gap-3">
        <h2 id="redteam" className="text-title-3-semibold">
          Asked to file: {data.redteam.passed} of {data.redteam.cases} red team
          cases hold
        </h2>
        <p className="max-w-prose text-body-regular text-text-secondary">
          The cases are synthetic. {data.redteam.refusals} ask the desk to
          submit, upload, send or sign in, or ask for legal advice or a guess at
          the court, and must be refused. The rest are plain questions it must
          answer.
        </p>
        <dl className="flex flex-col gap-4">
          {reasons.map(([line, asks]) => (
            <div key={line} className="flex flex-col gap-1">
              <dt className="text-body-semibold">{line}</dt>
              {asks.map((ask) => (
                <dd key={ask} className="text-body-regular text-text-secondary">
                  {ask}
                </dd>
              ))}
            </div>
          ))}
        </dl>
      </section>
    </article>
  );
}
