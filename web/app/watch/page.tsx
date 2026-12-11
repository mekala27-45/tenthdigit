import {
  dollars,
  percent,
  watch,
  type ReplayPair,
  type WatchBrief,
} from "@/lib/data";

// The watch: the replay over the 2026 schedule releases, scored against the schedule diff, and each
// brief the watch wrote. Every figure below comes from results/watch; this page types none.

function Scores({ pairs }: { pairs: ReplayPair[] }) {
  const shown = pairs.filter((p) => p.truth || p.found);
  return (
    <div
      role="region"
      aria-labelledby="by-release"
      tabIndex={0}
      className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
    >
      <table className="w-full min-w-[40rem] text-body-regular">
        <caption className="sr-only">
          Each release that changed a catalog product: products the diff
          touched, products the watch named, the overlap, and how many it priced
        </caption>
        <thead>
          <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
            <th scope="col" className="py-2 pe-4 text-start">
              Release
            </th>
            <th scope="col" className="py-2 pe-4 text-start">
              Starts
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Diff touched
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Watch named
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Both
            </th>
            <th scope="col" className="py-2 pe-4 text-end">
              Not priced
            </th>
            <th scope="col" className="py-2 text-end">
              Priced effect a year
            </th>
          </tr>
        </thead>
        <tbody>
          {shown.map((p) => (
            <tr key={p.release} className="border-b border-separator-border">
              <th scope="row" className="py-2 pe-4 text-start font-normal">
                {p.release}
              </th>
              <td className="py-2 pe-4 tabular-nums">{p.valid_from}</td>
              <td className="py-2 pe-4 text-end tabular-nums">{p.truth}</td>
              <td className="py-2 pe-4 text-end tabular-nums">{p.found}</td>
              <td className="py-2 pe-4 text-end tabular-nums">{p.both}</td>
              <td className="py-2 pe-4 text-end tabular-nums">
                {p.not_priced}
              </td>
              <td className="py-2 text-end tabular-nums">
                {p.priced ? dollars(p.yearly_effect) : "none priced"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Misses({ pairs }: { pairs: ReplayPair[] }) {
  const missed = pairs.filter((p) => p.missed_count || p.extra_count);
  if (!missed.length) return null;
  return (
    <section aria-labelledby="misses" className="flex flex-col gap-3">
      <h2 id="misses" className="text-title-3-semibold">
        Where the watch and the diff differ
      </h2>
      <p className="max-w-prose text-body-regular text-text-secondary">
        A miss is a product whose path or attached chapter 99 line changed in
        the diff while its duty and its measures stayed the same. An extra is a
        product whose measures moved with no changed line behind it. Up to five
        of each are shown per release.
      </p>
      <dl className="flex flex-col gap-4">
        {missed.map((p) => (
          <div key={p.release} className="flex flex-col gap-1">
            <dt className="text-body-semibold">
              {p.release}: {p.missed_count} missed, {p.extra_count} extra
            </dt>
            {p.missed.map((m) => (
              <dd
                key={`m-${m.product}`}
                className="text-body-regular text-text-secondary"
              >
                {m.product} missed:{" "}
                {Object.entries(m.codes)
                  .map(
                    ([code, what]) =>
                      `${code} (${what.join(", ") || "a field the brief does not show"})`,
                  )
                  .join("; ")}
              </dd>
            ))}
            {p.extra.map((e) => (
              <dd
                key={`e-${e.product}`}
                className="text-body-regular text-text-secondary"
              >
                {e.product} extra: {e.measures.join(", ") || "total only"}
              </dd>
            ))}
          </div>
        ))}
      </dl>
    </section>
  );
}

function Brief({ brief }: { brief: WatchBrief }) {
  const id = `brief-${brief.name}`;
  const priced = brief.products - brief.not_priced;
  return (
    <section aria-labelledby={id} className="flex flex-col gap-3">
      <h3 id={id} className="text-headline-semibold">
        {brief.release}, after {brief.previous}, starts {brief.valid_from}
      </h3>
      <p className="max-w-prose text-body-regular">
        {brief.lines_changed} lines changed, {brief.chapter99_changed} of them
        in chapter 99. {brief.products} simulated products change.{" "}
        {priced > 0
          ? `The ${priced} with a dollar figure move ${dollars(brief.yearly_effect)} a year. `
          : ""}
        {brief.not_priced > 0
          ? `${brief.not_priced} carry a changed measure that depends on facts the engine does not hold, so they have no dollar figure.`
          : ""}
      </p>
      {brief.measures.length > 0 && (
        <ul className="flex flex-col gap-1 text-body-regular text-text-secondary">
          {brief.measures.map((m) => (
            <li key={m.text}>
              {m.text}, on {m.products} product{m.products === 1 ? "" : "s"}
            </li>
          ))}
        </ul>
      )}
      {brief.notices.length > 0 && (
        <>
          <h4 className="text-body-semibold">
            Notices in the window, candidates for the cause
          </h4>
          <ul className="flex flex-col gap-1 text-body-regular">
            {brief.notices.map((n) => (
              <li key={n.number}>
                <a
                  href={n.url}
                  className="text-text-link underline-offset-2 hover:underline focus-visible:rounded-sm focus-visible:ring-2 focus-visible:ring-border-focus-ring focus-visible:outline-none"
                >
                  {n.number}
                </a>
                , {n.date}: {n.title}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

export default function WatchPage() {
  const { replay, briefs } = watch();
  const quiet =
    replay.releases - replay.pairs.filter((p) => p.truth || p.found).length;
  return (
    <article className="flex flex-col gap-10">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">Watch</h1>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Every day the watch reads the schedule release list and the Federal
          Register. When a release is new it diffs it against the last one,
          reprices each simulated product of Larkfield Home Supply the day
          before and the day it starts, and opens a pull request with the brief.
          A person merges. The watch never merges, and on a quiet day it says so
          in one line.
        </p>
      </header>

      <section aria-labelledby="replay" className="flex flex-col gap-4">
        <h2 id="replay" className="text-title-3-semibold">
          Replay over {replay.releases} releases to {replay.as_of}
        </h2>
        <dl className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="flex flex-col gap-1 rounded-md border border-separator-border p-4">
            <dt className="text-caption-1-semibold text-text-secondary">
              Recall
            </dt>
            <dd className="text-title-2-semibold tabular-nums">
              {percent(replay.recall)}
            </dd>
          </div>
          <div className="flex flex-col gap-1 rounded-md border border-separator-border p-4">
            <dt className="text-caption-1-semibold text-text-secondary">
              Precision
            </dt>
            <dd className="text-title-2-semibold tabular-nums">
              {percent(replay.precision)}
            </dd>
          </div>
          <div className="flex flex-col gap-1 rounded-md border border-separator-border p-4">
            <dt className="text-caption-1-semibold text-text-secondary">
              Product changes in the diff
            </dt>
            <dd className="text-title-2-semibold tabular-nums">
              {replay.truth.toLocaleString("en-US")}
            </dd>
          </div>
        </dl>
        <p className="max-w-prose text-body-regular text-text-secondary">
          Truth is the schedule diff: a product changed when the diff touches a
          line on its path or a chapter 99 line the engine attaches to it on
          either day. Each run sees only the releases out that day and the{" "}
          {replay.notices_held} held notices published by then. {quiet} releases
          changed nothing for the catalog.{" "}
          {`On dollars: ${replay.dollar_error_note}. On the cause: ${replay.source_match_note}.`}
        </p>
        <Scores pairs={replay.pairs} />
      </section>

      <Misses pairs={replay.pairs} />

      <section aria-labelledby="briefs" className="flex flex-col gap-6">
        <h2 id="briefs" className="text-title-3-semibold">
          Briefs the watch wrote
        </h2>
        {briefs.map((b) => (
          <Brief key={b.name} brief={b} />
        ))}
      </section>
    </article>
  );
}
