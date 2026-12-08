import type { Metadata } from "next";
import { Public_Sans } from "next/font/google";
import "@/styles/globals.css";
import "@/styles/brand.css";
import { Shell } from "@/components/tenthdigit/shell";

// Public Sans, the typeface of the United States Web Design System, set on the variable the BoardUI
// theme reads. A tariff schedule is a government document, and its codes read in tabular figures.
const publicSans = Public_Sans({ variable: "--font-inter", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Tenthdigit",
  description: "A customs desk for a simulated importer of home goods, on public data. Not customs or legal advice.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${publicSans.variable} h-full antialiased`}>
      <body className="min-h-full bg-background-full text-text-primary">
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
