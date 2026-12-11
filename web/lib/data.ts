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

export interface ReplayPair {
  previous: string;
  release: string;
  valid_from: string;
  lines_changed: number;
  chapter99_changed: number;
  truth: number;
  found: number;
  both: number;
  recall: number | null;
  precision: number | null;
  priced: number;
  not_priced: number;
  yearly_effect: string;
  notices: string[];
  quiet: boolean;
  missed: { product: string; codes: Record<string, string[]> }[];
  missed_count: number;
  extra: { product: string; measures: string[] }[];
  extra_count: number;
}

export interface WatchBrief {
  name: string;
  release: string;
  previous: string;
  valid_from: string;
  lines_changed: number;
  chapter99_changed: number;
  catalog_lines_changed: number;
  products: number;
  not_priced: number;
  yearly_effect: string;
  measures: { text: string; products: number }[];
  notices: {
    number: string;
    date: string;
    title: string;
    url: string;
    score: number;
  }[];
  notes: { date: string; text: string; url: string }[];
}

export interface Watch {
  replay: {
    as_of: string;
    products: number;
    notices_held: number;
    releases: number;
    loud: number;
    truth: number;
    found: number;
    both: number;
    recall: number | null;
    precision: number | null;
    priced_effect: string;
    not_priced: number;
    dollar_error_note: string;
    source_match_note: string;
    pairs: ReplayPair[];
  };
  briefs: WatchBrief[];
}

export const watch = (): Watch => read<Watch>("watch.json");

export interface SimRow {
  name: string;
  truth: number;
  mean: number;
  coverage: number;
  coverage_pct: number;
  bias_ok: boolean;
  cover_ok: boolean;
}

export interface Study {
  plan: { plan: string; registered: string; sha256: string };
  simulator: {
    plan_sha256: string;
    seed: number;
    replications: number;
    draws: { gap: number; event: number };
    pre_trend_planted: number;
    placebo_read_at: number;
    passes: boolean;
    gap: { rows: SimRow[]; passes: boolean };
    timing: {
      rows: SimRow[];
      placebo_excludes_zero: number;
      pre_trend_rejects_without: number;
      pre_trend_rejects_planted: number;
      placebo_excludes_zero_pct: number;
      pre_trend_rejects_without_pct: number;
      pre_trend_rejects_planted_pct: number;
      passes: boolean;
    };
    origin_shift: {
      rows: SimRow[];
      between_interval_from: number | null;
      passes: boolean;
    };
  };
  criteria: {
    bias_pct: number;
    absolute: number;
    cover_low_pct: number;
    cover_high_pct: number;
    placebo_max_pct: number;
    size_max_pct: number;
    power_min_pct: number;
    sizes: number[];
  };
}

export const study = (): Study => read<Study>("study.json");

export function percent(x: number | null): string {
  return x === null ? "not applicable" : `${(x * 100).toFixed(1)} percent`;
}
