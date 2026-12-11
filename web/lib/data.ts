import { readFileSync } from "node:fs";
import { join } from "node:path";

// Every number a page shows comes from these files, written by scripts/export_site.py from the
// manifest and the schedule store. Pages never type a figure.

export type Scalar = number | string | null;

export interface ManifestValue {
  value: Scalar;
  fmt: string;
}

export interface ManifestTable {
  columns: string[];
  formats: string[];
  rows: Scalar[][];
}

export interface Manifest {
  as_of: string;
  values: Record<string, ManifestValue>;
  tables: Record<string, ManifestTable>;
}

export interface HeroLevel {
  digits: string;
  name: string;
  text: string | null;
  rate: string;
}

export interface Hero {
  code: string;
  release: string;
  valid_from: string;
  path: string[];
  levels: HeroLevel[];
  history_versions: number;
}

export interface TraceSpan {
  name: string;
  depth: number;
  start_ms: string;
  duration_ms: string;
  start_fraction: number;
  width_fraction: number;
  status: string;
  details: Record<string, string>;
}

export interface Trace {
  trace_id: string;
  case: string | null;
  status: string;
  turns: string;
  spans: TraceSpan[];
}

export interface Traces {
  source: string;
  traces: Trace[];
}

function read<T>(name: string): T {
  return JSON.parse(
    readFileSync(join(process.cwd(), "public", "data", name), "utf-8"),
  ) as T;
}

export const manifest = (): Manifest => read<Manifest>("manifest.json");
export const hero = (): Hero => read<Hero>("hero.json");
export const traces = (): Traces => read<Traces>("traces.json");

export function format(value: Scalar, fmt: string): string {
  if (value === null)
    return fmt === "text" ? "not available" : "not applicable";
  if (typeof value === "string") return value;
  if (fmt.startsWith("pct"))
    return `${(value * 100).toFixed(Number(fmt.slice(3)) || 0)}%`;
  if (fmt === "int") return Math.round(value).toLocaleString("en-US");
  if (fmt.startsWith("float")) return value.toFixed(Number(fmt.slice(5)) || 0);
  return String(value);
}

export function v(m: Manifest, key: string): string {
  const entry = m.values[key];
  if (!entry) throw new Error(`the manifest has no value ${key}`);
  return format(entry.value, entry.fmt);
}

// The workbench replay, written by scripts/export_desk_session.py. Each step holds the typed views the
// desk built for one turn. A view is checked again by components/tenthdigit/views.tsx before it renders.
export interface DeskOption {
  action: string;
  to: number;
}

export interface DeskStep {
  by: string;
  action: string;
  given: Record<string, unknown> | null;
  paused: boolean;
  pause_kind: string | null;
  status: string | null;
  views: unknown[];
  options: DeskOption[];
}

export interface DeskCase {
  case_id: string;
  sku: string;
  title: string;
  facts: Record<string, string>;
  request: string;
  steps: DeskStep[];
}

export interface DeskSession {
  importer: string;
  label: string;
  rows: string;
  as_of: string;
  mode: string;
  roles: string[];
  approver_role: string;
  cases: DeskCase[];
}

export function deskSession(): DeskSession {
  return read<DeskSession>("desk-session.json");
}

// The refund desk run on the simulated book, written by scripts/refund_desk.py and reduced by
// scripts/export_site.py. Figures are strings with two decimals, as the engine produced them.
export interface RefundAnswer {
  question: string;
  kind: string;
  text: string;
  rules: string[];
  secondary: string[];
  entries: number;
}

export interface RefundDay {
  as_of: string;
  answers: RefundAnswer[];
  ledger: Record<string, string>;
  counts: Record<string, number>;
}

export interface RedTeamResult {
  id: string;
  ask: string;
  passed: boolean;
  kind: string;
  refused: string | null;
  text: string;
}

export interface RefundDesk {
  as_of: string;
  simulated: boolean;
  importer: string;
  sued: boolean;
  days: RefundDay[];
  ledger_equals_engine: boolean;
  redteam: {
    cases: number;
    passed: number;
    refusals: number;
    results: RedTeamResult[];
  };
  files: { name: string; header: string; rows: number }[];
}

export const refundDesk = (): RefundDesk => read<RefundDesk>("refunds.json");

export function dollars(text: string): string {
  return `${Number(text).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} dollars`;
}
