"use client";

import { useRef, useState } from "react";
import { Button } from "@/components/base/buttons/button";
import { Chip } from "@/components/base/badges/chip";
import type { ChipColor } from "@/components/base/badges/chip";
import { SegmentedControl, SegmentedControlItem } from "@/components/base/segmented-control/segmented-control";
import type { DeskCase, DeskSession, DeskStep } from "@/lib/data";
import { cx } from "@/utils/cx";
import { Views } from "./views";

// The workbench. With no service address it replays the turns the desk recorded for the simulated
// queue; every view still passes the registry checks. With NEXT_PUBLIC_TENTHDIGIT_SERVICE set at build
// time, the same views come from the service and the buttons call it. A role switch stands in for
// sign in, and the service enforces it too: only a compliance manager approves.
const SERVICE = process.env.NEXT_PUBLIC_TENTHDIGIT_SERVICE ?? "";

interface LiveTurn {
  case_id: string;
  paused: boolean;
  pause_kind: string | null;
  status: string | null;
  views: unknown[];
}

const ACTION_LABEL: Record<string, string> = {
  start: "started the case",
  answer: "answered the question",
  approve: "approved the decision",
  decline: "declined the decision",
};

function standing(step: { paused: boolean; pause_kind: string | null; status: string | null }): {
  text: string;
  color: ChipColor;
} {
  if (step.paused) {
    return step.pause_kind === "approval"
      ? { text: "waiting on approval", color: "yellow" }
      : { text: "waiting on a fact", color: "cyan" };
  }
  if (step.status === "accepted") return { text: "accepted", color: "lime" };
  if (step.status === "declined" || step.status === "refused") return { text: String(step.status), color: "rose" };
  return { text: String(step.status ?? "not started"), color: "neutral" };
}

async function call(path: string, body: unknown): Promise<LiveTurn> {
  const response = await fetch(`${SERVICE}${path}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "the service refused the request");
  return data as LiveTurn;
}

export function Workbench({ session }: { session: DeskSession }) {
  const live = SERVICE !== "";
  const [role, setRole] = useState(session.roles[0]);
  const [selected, setSelected] = useState(session.cases[0].case_id);
  const [at, setAt] = useState<Record<string, number>>({});
  const [liveTurns, setLiveTurns] = useState<Record<string, LiveTurn>>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);

  const current: DeskCase = session.cases.find((c) => c.case_id === selected) ?? session.cases[0];
  const index = at[current.case_id] ?? 0;
  const step: DeskStep = current.steps[index];
  const trail = path(current, index);
  const liveTurn = liveTurns[current.case_id];

  function move(to: number, note: string) {
    setAt({ ...at, [current.case_id]: to });
    setMessage(note);
    heading.current?.focus();
  }

  async function act(run: () => Promise<LiveTurn>) {
    setBusy(true);
    try {
      const turn = await run();
      setLiveTurns({ ...liveTurns, [current.case_id]: turn });
      setMessage(`The case is now ${standing(turn).text}.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "The service could not be reached.");
    } finally {
      setBusy(false);
      heading.current?.focus();
    }
  }

  const recorded = (() => {
    const next = step.options.find((o) => o.action === "answer");
    const given = next ? current.steps[next.to].given : null;
    return given ? Object.fromEntries(Object.entries(given).map(([k, v]) => [k, String(v)])) : null;
  })();

  const actions = {
    role,
    busy,
    live,
    recorded,
    approvalChoices: step.options.map((o) => o.action),
    onAnswer: (facts: Record<string, string>) => {
      if (live && liveTurn) {
        void act(() => call(`/desk/cases/${liveTurn.case_id}/resume`, { role, facts }));
        return;
      }
      const option = step.options.find((o) => o.action === "answer");
      if (option) move(option.to, `The ${role} answered. The case is now ${standing(current.steps[option.to]).text}.`);
    },
    onDecide: (approved: boolean, approver: string, note: string) => {
      if (live && liveTurn) {
        void act(() =>
          call(`/desk/cases/${liveTurn.case_id}/resume`, { role, approval: { approver, approved, note } }),
        );
        return;
      }
      const option = step.options.find((o) => o.action === (approved ? "approve" : "decline"));
      if (option) move(option.to, `The ${role} ${approved ? "approved" : "declined"} the decision.`);
    },
  };

  const startLive = () =>
    act(() =>
      call("/desk/cases", {
        case_id: `${current.case_id}-${Date.now().toString(36)}`,
        role,
        facts: current.facts,
        as_of: session.as_of,
        request: current.request,
      }),
    );

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <span id="role-label" className="text-body-medium text-text-primary">
            Acting as
          </span>
          <SegmentedControl
            aria-labelledby="role-label"
            selectedKeys={[role]}
            onSelectionChange={(keys) => {
              const next = [...keys][0];
              if (typeof next === "string") setRole(next);
            }}
          >
            {session.roles.map((r) => (
              <SegmentedControlItem key={r} id={r}>
                {r}
              </SegmentedControlItem>
            ))}
          </SegmentedControl>
        </div>
        <Button
          variant="ghost"
          size="small"
          onClick={() => {
            setAt({});
            setLiveTurns({});
            setMessage("The demo is back at its seeded state.");
          }}
        >
          Reset the demo
        </Button>
      </div>

      <p role="status" aria-live="polite" className="min-h-6 text-body-regular text-text-secondary">
        {message}
      </p>

      <div className="grid gap-6 lg:grid-cols-[18rem_1fr]">
        <nav aria-label="Product queue" className="flex flex-col gap-2">
          <h2 className="text-caption-1-semibold text-text-secondary">
            Queue for {session.importer} (simulated)
          </h2>
          <ul className="flex flex-col gap-2">
            {session.cases.map((c) => {
              const s = live && liveTurns[c.case_id] ? liveTurns[c.case_id] : c.steps[at[c.case_id] ?? 0];
              const mark = standing(s);
              const isSelected = c.case_id === current.case_id;
              return (
                <li key={c.case_id}>
                  <button
                    type="button"
                    aria-current={isSelected ? "true" : undefined}
                    onClick={() => setSelected(c.case_id)}
                    className={cx(
                      "flex w-full flex-col items-start gap-1 rounded-lg border p-3 text-start outline-none",
                      "focus-visible:ring-2 focus-visible:ring-border-focus-ring",
                      isSelected
                        ? "border-accent-600 bg-background-secondary-default"
                        : "border-separator-border bg-background-primary-default hover:bg-background-secondary-default",
                    )}
                  >
                    <span className="text-caption-1-regular text-text-secondary">{c.sku}</span>
                    <span className="text-body-medium text-text-primary">{c.title}</span>
                    <Chip variant="caption" color={mark.color}>
                      {mark.text}
                    </Chip>
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>

        <section aria-labelledby="case-heading" className="flex min-w-0 flex-col gap-4">
          <header className="flex flex-col gap-2">
            <h2
              id="case-heading"
              ref={heading}
              tabIndex={-1}
              className="rounded-sm text-title-3-semibold text-text-primary outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
            >
              {current.title}
            </h2>
            <dl className="flex flex-wrap gap-x-6 gap-y-1 text-body-regular">
              {Object.entries(current.facts).map(([k, val]) => (
                <div key={k} className="flex gap-2">
                  <dt className="text-text-secondary">{k}</dt>
                  <dd className="text-text-primary">{val}</dd>
                </div>
              ))}
            </dl>
            {current.request ? (
              <p className="text-body-regular text-text-secondary">The buyer asked: {current.request}</p>
            ) : null}
          </header>

          {live ? (
            liveTurn ? (
              <Views views={liveTurn.views} actions={actions} />
            ) : (
              <div className="flex flex-col items-start gap-3 rounded-lg border border-dashed border-separator-border p-4">
                <p className="text-body-regular text-text-secondary">This case has not been sent to the desk.</p>
                <Button variant="primary" disabled={busy} onClick={() => void startLive()}>
                  Classify with the desk
                </Button>
              </div>
            )
          ) : (
            <>
              <ol aria-label="What happened so far" className="flex flex-col gap-1 text-caption-1-regular text-text-secondary">
                {trail.map((i) => (
                  <li key={i}>
                    The {current.steps[i].by} {ACTION_LABEL[current.steps[i].action] ?? current.steps[i].action}.
                  </li>
                ))}
              </ol>
              <Views views={step.views} actions={actions} />
            </>
          )}
        </section>
      </div>
    </div>
  );
}

// The steps from the start to the one shown, following the options that lead there.
function path(c: DeskCase, to: number): number[] {
  const out = [to];
  let here = to;
  while (here !== 0) {
    const from = c.steps.findIndex((s) => s.options.some((o) => o.to === here));
    if (from < 0) break;
    out.unshift(from);
    here = from;
  }
  return out;
}
