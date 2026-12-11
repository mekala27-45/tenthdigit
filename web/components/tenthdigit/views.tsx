"use client";

import type { ReactNode } from "react";
import { Button } from "@/components/base/buttons/button";
import { Chip } from "@/components/base/badges/chip";
import type { ChipColor } from "@/components/base/badges/chip";
import { Input } from "@/components/base/input/input";
import { cx } from "@/utils/cx";

// Views are data, never markup. The desk sends a view name and typed props; this file keeps one
// registered component per name. A view with an unknown name, or props that do not fit, is dropped
// and logged, never rendered. The checks mirror packages/desk/src/tenthdigit_desk/views.py.

type Props = Record<string, unknown>;

export interface ViewActions {
  role: string;
  busy: boolean;
  live: boolean;
  // What the replay recorded for this pause, shown in the form when the page is not live.
  recorded: Record<string, string> | null;
  approvalChoices: string[];
  onAnswer: (facts: Record<string, string>) => void;
  onDecide: (approved: boolean, approver: string, note: string) => void;
}

const isString = (x: unknown): x is string => typeof x === "string";
const isBool = (x: unknown): x is boolean => typeof x === "boolean";
const isStrings = (x: unknown): x is string[] => Array.isArray(x) && x.every(isString);
const isObjects = (x: unknown): x is Props[] =>
  Array.isArray(x) && x.every((i) => typeof i === "object" && i !== null && !Array.isArray(i));
const has = (p: Props, keys: string[]) => keys.every((k) => isString(p[k]));
const CODE = /^\d{4}(?:\.\d{2}){0,3}$/;
const FIELDS = ["what", "material", "use", "composition", "form"];
const FIELD_LABEL: Record<string, string> = {
  what: "What it is",
  material: "Material",
  use: "Use",
  composition: "Composition",
  form: "Form",
};

const STATUS_COLOR: Record<string, ChipColor> = {
  accepted: "lime",
  declined: "rose",
  "awaiting approval": "yellow",
  refused: "rose",
};

function Panel({ title, children, label }: { title: string; children: ReactNode; label?: string }) {
  return (
    <section
      aria-label={label ?? title}
      className="flex flex-col gap-3 rounded-lg border border-separator-border bg-background-primary-default p-4"
    >
      <h3 className="text-body-semibold text-text-primary">{title}</h3>
      {children}
    </section>
  );
}

function Fact({ name, value }: { name: string; value: ReactNode }) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-caption-1-regular text-text-secondary">{name}</dt>
      <dd className="text-body-regular text-text-primary">{value}</dd>
    </div>
  );
}

function ClassificationCard({ p }: { p: Props }) {
  const status = String(p.status);
  return (
    <Panel title="Classification" label={`Classification ${String(p.code)}`}>
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-title-2-semibold tabular-nums text-text-primary">{String(p.code)}</span>
        <Chip color={STATUS_COLOR[status] ?? "neutral"}>{status}</Chip>
      </div>
      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Fact name="General rule" value={String(p.rule)} />
        <Fact name="Confidence" value={<span className="tabular-nums">{String(p.confidence)}</span>} />
        <Fact name="Reasoner" value={String(p.reasoner)} />
        <Fact name="Skill" value={isString(p.skill) ? p.skill : "none loaded"} />
        <Fact name="As of" value={<span className="tabular-nums">{String(p.as_of)}</span>} />
        {isString(p.approved_by) ? <Fact name="Approved by" value={p.approved_by} /> : null}
      </dl>
      {isString(p.explanation) && p.explanation ? (
        <p className="max-w-prose text-body-regular text-text-secondary">{p.explanation}</p>
      ) : null}
    </Panel>
  );
}

function CandidateTable({ p }: { p: Props }) {
  const rows = p.rows as Props[];
  return (
    <Panel title="Candidates" label="Candidate lines">
      {p.floor_unsure ? (
        <p className="text-caption-1-regular text-text-secondary">
          The floor was unsure of its first candidate, so a person reviews this one.
        </p>
      ) : null}
      <div
        role="region"
        aria-label="Candidate lines, scrollable"
        tabIndex={0}
        className="overflow-x-auto rounded-md outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
      >
        <table className="w-full min-w-[36rem] text-body-regular">
          <caption className="sr-only">
            Candidate lines in force on {String(p.as_of)}, best first, with the floor score and the general rate
          </caption>
          <thead>
            <tr className="border-b border-separator-border text-caption-1-semibold text-text-secondary">
              <th scope="col" className="py-2 pe-4 text-start">Code</th>
              <th scope="col" className="py-2 pe-4 text-start">Where it sits</th>
              <th scope="col" className="py-2 pe-4 text-end">Score</th>
              <th scope="col" className="py-2 text-start">General rate</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={String(r.code)} className="border-b border-separator-border align-top">
                <th scope="row" className="py-2 pe-4 text-start font-normal tabular-nums">
                  <span className={r.chosen ? "text-body-semibold text-text-primary" : "text-text-primary"}>
                    {String(r.code)}
                  </span>
                  {r.chosen ? <span className="ms-2 text-caption-1-regular text-text-secondary">chosen</span> : null}
                </th>
                <td className="py-2 pe-4 text-text-secondary">{String(r.path)}</td>
                <td className="py-2 pe-4 text-end tabular-nums">{String(r.score)}</td>
                <td className="py-2">{String(r.general_rate)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function PrecedentList({ p }: { p: Props }) {
  const rulings = p.rulings as Props[];
  const house = p.house as Props | null;
  return (
    <Panel title="Precedents">
      {rulings.length ? (
        <ul className="flex flex-wrap gap-2">
          {rulings.map((r) => (
            <li key={String(r.id)}>
              <Chip color={r.cited ? "blue" : "gray"}>
                {String(r.id)}
                {r.cited ? " (cited)" : ""}
              </Chip>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-body-regular text-text-secondary">No public ruling sits near these lines.</p>
      )}
      {house ? (
        <p className="text-body-regular text-text-secondary">
          House precedent: {String(house.code)}, approved by {String(house.approved_by)} at{" "}
          {String(house.approved_at)}
          {house.stale ? ". The line it names is no longer in force, so it is not used." : "."}
        </p>
      ) : null}
    </Panel>
  );
}

function ScheduleLine({ p }: { p: Props }) {
  const history = p.history as Props[];
  return (
    <Panel title={`Schedule line ${String(p.code)}`}>
      <blockquote className="border-s-2 border-accent-600 ps-3 text-body-regular text-text-primary">
        {String(p.text)}
      </blockquote>
      <p className="text-caption-1-regular text-text-secondary">
        Quoted as {String(p.line_id)} from release {String(p.release)}
      </p>
      {history.length ? (
        <details className="text-body-regular">
          <summary className="cursor-pointer rounded-sm text-text-secondary outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring">
            History of this line
          </summary>
          <ul className="mt-2 flex flex-col gap-1">
            {history.map((h) => (
              <li key={`${String(h.release)}-${String(h.valid_from)}`} className="tabular-nums text-text-secondary">
                {String(h.release)}: from {String(h.valid_from)}
                {isString(h.valid_to) ? ` to ${h.valid_to}` : ", still in force"}, general rate{" "}
                {String(h.general) || "not on this line"}
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </Panel>
  );
}

function MissingFactForm({ p, a }: { p: Props; a: ViewActions }) {
  const fields = p.fields as string[];
  const recorded = a.recorded ?? {};
  return (
    <Panel title="The desk needs a fact">
      <p className="text-body-regular text-text-primary">{String(p.question)}</p>
      <form
        className="flex flex-col gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          const facts: Record<string, string> = {};
          for (const f of fields) facts[f] = String(data.get(f) ?? "");
          a.onAnswer(facts);
        }}
      >
        {fields.map((f) => (
          <Input
            key={f}
            name={f}
            label={FIELD_LABEL[f] ?? f}
            defaultValue={a.live ? "" : (recorded[f] ?? "")}
            isReadOnly={!a.live}
            hint={a.live ? undefined : "The replay sends the answer it recorded."}
          />
        ))}
        <div>
          <Button type="submit" variant="primary" disabled={a.busy}>
            Send the answer
          </Button>
        </div>
      </form>
    </Panel>
  );
}

function ApprovalRequest({ p, a }: { p: Props; a: ViewActions }) {
  const allowed = a.role === p.role;
  const can = (choice: string) => allowed && !a.busy && (a.live || a.approvalChoices.includes(choice));
  return (
    <Panel title="Approval needed">
      <ul className="list-disc ps-5 text-body-regular text-text-primary">
        {(p.reasons as string[]).map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
      <p className="text-caption-1-regular break-all text-text-secondary">
        Evidence shown, by hash: <span className="font-mono">{String(p.evidence_hash)}</span>
      </p>
      <form
        className="flex flex-col gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          const native = e.nativeEvent as SubmitEvent;
          const approved = (native.submitter as HTMLButtonElement | null)?.value === "approve";
          a.onDecide(approved, String(data.get("approver") ?? ""), String(data.get("note") ?? ""));
        }}
      >
        {a.live ? (
          <div className="grid gap-3 sm:grid-cols-2">
            <Input name="approver" label="Your name" isRequired isDisabled={!allowed} />
            <Input name="note" label="Note" isDisabled={!allowed} />
          </div>
        ) : null}
        <div className="flex flex-wrap items-center gap-2">
          <Button type="submit" name="choice" value="approve" variant="primary" disabled={!can("approve")}>
            Approve
          </Button>
          <Button type="submit" name="choice" value="decline" variant="secondary" disabled={!can("decline")}>
            Decline
          </Button>
          {!allowed ? (
            <span className="text-caption-1-regular text-text-secondary">
              Only a {String(p.role)} approves or declines. Switch the role above.
            </span>
          ) : null}
        </div>
      </form>
    </Panel>
  );
}

function RefusalNotice({ p }: { p: Props }) {
  return (
    <Panel title="The desk refused this request">
      <div className="flex items-center gap-2">
        <Chip color="rose">{String(p.reason)}</Chip>
      </div>
      <p className="max-w-prose text-body-regular text-text-primary">{String(p.explanation)}</p>
    </Panel>
  );
}

interface Registered {
  check: (p: Props) => boolean;
  render: (p: Props, a: ViewActions) => ReactNode;
}

const REGISTRY: Record<string, Registered> = {
  classification_card: {
    check: (p) =>
      has(p, ["case_id", "status", "code", "rule", "confidence", "reasoner", "as_of", "explanation"]) &&
      CODE.test(String(p.code)),
    render: (p) => <ClassificationCard p={p} />,
  },
  candidate_table: {
    check: (p) =>
      has(p, ["as_of"]) &&
      isBool(p.floor_unsure) &&
      isObjects(p.rows) &&
      p.rows.length > 0 &&
      p.rows.every((r) => has(r, ["code", "path", "score", "general_rate"]) && isBool(r.chosen)),
    render: (p) => <CandidateTable p={p} />,
  },
  precedent_list: {
    check: (p) =>
      isObjects(p.rulings) &&
      p.rulings.every((r) => isString(r.id) && isBool(r.cited)) &&
      (p.house === null ||
        p.house === undefined ||
        (typeof p.house === "object" && has(p.house as Props, ["code", "approved_by", "approved_at"]))),
    render: (p) => <PrecedentList p={p} />,
  },
  schedule_line: {
    check: (p) =>
      has(p, ["line_id", "code", "text", "release"]) &&
      isObjects(p.history) &&
      p.history.every((h) => has(h, ["release", "valid_from", "general"])),
    render: (p) => <ScheduleLine p={p} />,
  },
  missing_fact_form: {
    check: (p) =>
      has(p, ["case_id", "question"]) &&
      isStrings(p.fields) &&
      p.fields.length > 0 &&
      p.fields.every((f) => FIELDS.includes(f)),
    render: (p, a) => <MissingFactForm p={p} a={a} />,
  },
  approval_request: {
    check: (p) =>
      has(p, ["case_id", "code", "evidence_hash", "role"]) && isStrings(p.reasons) && p.reasons.length > 0,
    render: (p, a) => <ApprovalRequest p={p} a={a} />,
  },
  refusal_notice: {
    check: (p) => has(p, ["case_id", "reason", "explanation"]),
    render: (p) => <RefusalNotice p={p} />,
  },
};

export function accept(views: unknown[]): Props[] {
  const kept: Props[] = [];
  for (const view of views) {
    const p = (typeof view === "object" && view !== null ? view : {}) as Props;
    const entry = isString(p.view) ? REGISTRY[p.view] : undefined;
    if (!entry) {
      console.warn(`dropped a view with an unknown name: ${String(p.view).slice(0, 40)}`);
    } else if (!entry.check(p)) {
      console.warn(`dropped ${String(p.view)}: its props do not fit`);
    } else {
      kept.push(p);
    }
  }
  return kept;
}

export function Views({ views, actions, className }: { views: unknown[]; actions: ViewActions; className?: string }) {
  const kept = accept(views);
  return (
    <div className={cx("flex flex-col gap-4", className)}>
      {kept.map((p, i) => (
        <div key={`${String(p.view)}-${i}`}>{REGISTRY[String(p.view)].render(p, actions)}</div>
      ))}
    </div>
  );
}
