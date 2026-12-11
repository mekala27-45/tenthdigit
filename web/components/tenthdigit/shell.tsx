"use client";

import type { ReactNode } from "react";
import {
  RiBarChartGroupedLine,
  RiBookOpenLine,
  RiFlaskLine,
  RiHomeLine,
  RiMoneyDollarCircleLine,
  RiPulseLine,
  RiRadarLine,
  RiStackLine,
} from "@remixicon/react";
import { usePathname } from "next/navigation";
import type { ComponentType } from "react";
import { cx } from "@/utils/cx";
import { STATEMENT } from "@/lib/statement";

// Only the pages that exist are in the navigation. BoardUI's free sidebar ships with a sample user and team card that
// names a real person; it cannot be hidden without editing the component, so this navigation is
// built on BoardUI tokens instead. DECISIONS.md records why.
interface NavItem {
  key: string;
  label: string;
  icon: ComponentType<{ className?: string }>;
  href: string;
}

const NAV: NavItem[] = [
  { key: "home", label: "Home", icon: RiHomeLine, href: "/" },
  { key: "desk", label: "Desk", icon: RiStackLine, href: "/desk/" },
  { key: "lab", label: "Lab", icon: RiFlaskLine, href: "/lab/" },
  { key: "watch", label: "Watch", icon: RiRadarLine, href: "/watch/" },
  {
    key: "refunds",
    label: "Refunds",
    icon: RiMoneyDollarCircleLine,
    href: "/refunds/",
  },
  {
    key: "study",
    label: "Study",
    icon: RiBarChartGroupedLine,
    href: "/study/",
  },
  { key: "traces", label: "Traces", icon: RiPulseLine, href: "/traces/" },
  { key: "about", label: "About", icon: RiBookOpenLine, href: "/about/" },
];

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname() ?? "/";
  const selected = path.startsWith("/desk")
    ? "desk"
    : path.startsWith("/lab")
      ? "lab"
      : path.startsWith("/watch")
        ? "watch"
        : path.startsWith("/refunds")
          ? "refunds"
          : path.startsWith("/study")
            ? "study"
            : path.startsWith("/traces")
              ? "traces"
              : path.startsWith("/about")
                ? "about"
                : "home";
  return (
    <div className="flex min-h-screen bg-background-full">
      <a
        href="#main"
        className="sr-only rounded-xl bg-background-primary-default px-3 py-2 text-body-medium text-text-primary focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus-visible:ring-2 focus-visible:ring-border-focus-ring"
      >
        Skip to main content
      </a>
      <aside className="hidden w-60 shrink-0 p-3 lg:block">
        <nav
          aria-label="Pages"
          className="sticky top-3 flex flex-col gap-1 rounded-3xl border border-border-button-default bg-background-primary-default p-3"
        >
          <span className="px-2 pb-3 text-headline-medium text-text-primary">
            Tenthdigit
          </span>
          {NAV.map((item) => (
            <a
              key={item.key}
              href={item.href}
              aria-current={selected === item.key ? "page" : undefined}
              className={cx(
                "flex items-center gap-2 rounded-xl px-2 py-2 text-body-medium text-text-secondary outline-none transition-colors duration-150 motion-reduce:transition-none",
                "hover:bg-background-secondary-hover focus-visible:ring-2 focus-visible:ring-border-focus-ring",
                selected === item.key &&
                  "bg-background-secondary-default text-text-primary",
              )}
            >
              <item.icon
                aria-hidden="true"
                className="size-5 text-foreground-icon-secondary"
              />
              {item.label}
            </a>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <p
          className="border-b border-separator-border px-6 py-3 text-caption-1-regular text-text-secondary"
          role="note"
        >
          {STATEMENT}
        </p>
        <nav aria-label="Pages" className="flex gap-4 px-6 pt-2 lg:hidden">
          {NAV.map((item) => (
            <a
              key={item.key}
              href={item.href}
              aria-current={selected === item.key ? "page" : undefined}
              className="rounded-md py-2 text-body-medium text-text-secondary outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring aria-[current=page]:text-text-primary"
            >
              {item.label}
            </a>
          ))}
        </nav>
        <main
          id="main"
          tabIndex={-1}
          className="mx-auto w-full max-w-4xl flex-1 px-6 py-10 outline-none"
        >
          {children}
        </main>
      </div>
    </div>
  );
}
