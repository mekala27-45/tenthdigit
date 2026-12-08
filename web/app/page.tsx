import { hero, manifest, v } from "@/lib/data";

export default function Home() {
  const h = hero();
  const m = manifest();
  return (
    <article className="flex flex-col gap-12">
      <section aria-labelledby="hero-code" className="flex flex-col gap-6">
        <h1 id="hero-code" className="sr-only">
          Tenthdigit
        </h1>
        <p className="text-body-regular text-text-secondary">
          One line of the United States tariff schedule, as in force on {h.valid_from} ({h.release}).
        </p>
        <ol className="grid grid-cols-2 gap-px overflow-hidden rounded-3xl border border-border-button-default bg-separator-border sm:grid-cols-4">
          {h.levels.map((level) => (
            <li key={level.name} className="flex flex-col gap-2 bg-background-primary-default p-5">
              <span className="font-sans text-[2.75rem] leading-none font-semibold tabular-nums text-accent-700">
                {level.digits}
              </span>
              <span className="text-caption-1-semibold text-text-primary">{level.name}</span>
              <span className="text-caption-1-regular text-text-secondary">{level.text}</span>
            </li>
          ))}
        </ol>
        <p className="max-w-prose text-body-regular text-text-secondary">
          The tenth digit is where a product lands. Tenthdigit proposes that code for a product with the
          schedule text quoted exactly, or says which fact is missing. A licensed broker decides.
        </p>
      </section>

      <section aria-labelledby="status" className="flex flex-col gap-3">
        <h2 id="status" className="text-title-3-semibold">
          Where the build stands
        </h2>
        <p className="max-w-prose text-body-regular text-text-secondary">
          {v(m, "done.count.done")} of {v(m, "done.count.all")} items in the definition of done are done.
          The ledger holds {v(m, "ledger.count.all")} capabilities: {v(m, "ledger.count.ran")} ran in a
          workflow and {v(m, "ledger.count.not_built")} are not built yet. Nothing here claims more than
          the ledger holds.
        </p>
      </section>

      <section aria-labelledby="runs" className="flex flex-col gap-3">
        <h2 id="runs" className="text-title-3-semibold">
          What runs today
        </h2>
        <ul className="flex max-w-prose list-disc flex-col gap-2 pl-5 text-body-regular text-text-secondary">
          <li>
            The schedule store: {v(m, "cap.schedule.store.releases")} releases from{" "}
            {v(m, "cap.schedule.store.first_release")} to {v(m, "cap.schedule.store.last_release")},{" "}
            {v(m, "cap.schedule.store.line_versions")} line versions, readable as of any date.
          </li>
          <li>
            Schedule search alone places {v(m, "trackb.search.exact4.value")} of the transfer test products
            under the right heading. It is the control every later model must beat.
          </li>
          <li>Two read only tool servers that pass protocol conformance over three transports.</li>
        </ul>
      </section>
    </article>
  );
}
