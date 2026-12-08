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

function read<T>(name: string): T {
  return JSON.parse(readFileSync(join(process.cwd(), "public", "data", name), "utf-8")) as T;
}

export const manifest = (): Manifest => read<Manifest>("manifest.json");
export const hero = (): Hero => read<Hero>("hero.json");

export function format(value: Scalar, fmt: string): string {
  if (value === null) return fmt === "text" ? "not available" : "not applicable";
  if (typeof value === "string") return value;
  if (fmt.startsWith("pct")) return `${(value * 100).toFixed(Number(fmt.slice(3)) || 0)}%`;
  if (fmt === "int") return Math.round(value).toLocaleString("en-US");
  if (fmt.startsWith("float")) return value.toFixed(Number(fmt.slice(5)) || 0);
  return String(value);
}

export function v(m: Manifest, key: string): string {
  const entry = m.values[key];
  if (!entry) throw new Error(`the manifest has no value ${key}`);
  return format(entry.value, entry.fmt);
}
