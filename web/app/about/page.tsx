import { STATEMENT } from "@/lib/statement";

const SOURCES = [
  ["United States tariff schedule", "USITC release list and archive files", "Public domain"],
  ["ATLAS precedents", "Hugging Face, flexifyai", "MIT"],
  ["HSCodeComp", "Hugging Face, ATH-MaaS", "Apache 2.0"],
  ["Federal Register notices", "federalregister.gov API", "Public domain"],
];

export default function About() {
  return (
    <article className="flex max-w-prose flex-col gap-8">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-1-medium">About</h1>
        <p className="text-body-regular text-text-secondary">{STATEMENT}</p>
      </header>
      <section aria-labelledby="sources" className="flex flex-col gap-3">
        <h2 id="sources" className="text-title-3-semibold">Sources</h2>
        <ul className="flex flex-col gap-2 text-body-regular">
          {SOURCES.map(([name, where, licence]) => (
            <li key={name}>
              <span className="text-text-primary">{name}</span>
              <span className="text-text-secondary">: {where}. {licence}.</span>
            </li>
          ))}
        </ul>
        <p className="text-body-regular text-text-secondary">
          The official rulings site refuses scripted requests, and that is respected. The explanatory notes
          of the World Customs Organization are copyrighted and are not used.
        </p>
      </section>
      <section aria-labelledby="built" className="flex flex-col gap-3">
        <h2 id="built" className="text-title-3-semibold">How it was built</h2>
        <p className="text-body-regular text-text-secondary">
          Ajay Mekala wrote the plan and built it in sessions with Claude, an AI coding assistant. Every
          commit says so. Gates check every commit for the statement, plain wording and numbers that come
          from the results, and a ledger decides what may be claimed. The importer, Larkfield Home Supply,
          is fictional, and every screen that shows its data labels it simulated.
        </p>
      </section>
    </article>
  );
}
