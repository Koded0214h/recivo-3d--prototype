import type { ReactNode } from "react";
import { Link } from "react-router";
import { Logo } from "../components/Logo";
import { trades } from "../trades";

/** Simple line drawings, keyed by trade slug. Red marks the fault. */
const DRAWINGS: Record<string, ReactNode> = {
  plumbing: (
    <>
      <path d="M40 34h120M58 34v30q0 8 8 8h48q8 0 8-8V34M90 72v12M90 34V14q0-6 6-6h8q6 0 6 6v6" />
      <path className="stroke-fault" d="M90 84v14q0 14 13 14t13-14v-6" />
      <path d="M116 92v-4h44" />
    </>
  ),
  roofing: (
    <>
      <path d="M52 64v48h96V64M30 70 58 24h84l28 46z" />
      <path className="stroke-fault" d="M84 24h32l8 46H76z" />
    </>
  ),
  phone: (
    <>
      <rect x="70" y="8" width="60" height="106" rx="9" />
      <path d="M136 36v18" />
      <path className="stroke-fault" d="M118 18 106 34l10 12M106 34 88 30M106 34l-8 22" />
      <rect className="stroke-fault" x="84" y="66" width="32" height="34" rx="3" />
    </>
  ),
};

export function Home() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6">
      <header>
        <Logo />
      </header>
      <main className="py-12 sm:py-20">
        <h1 className="text-4xl font-bold tracking-tight text-balance sm:text-5xl">Pick a job and fix it</h1>
        <p className="mt-3 max-w-prose text-lg text-muted">
          Find the fault, take out the bad part and put in a new one, all in 3D.
        </p>
        <ul className="mt-10 grid gap-4 md:grid-cols-3">
          {trades.map((trade) => (
            <li key={trade.id}>
              <Link
                to={`/${trade.slug}`}
                className="group flex h-full flex-col rounded-xl border border-line bg-panel p-5 transition-colors hover:border-accent"
              >
                <svg
                  viewBox="0 0 200 122"
                  aria-hidden
                  className="h-32 w-full fill-none stroke-ink"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  {DRAWINGS[trade.slug]}
                </svg>
                <h2 className="mt-5 text-xl font-bold">{trade.name}</h2>
                <p className="mt-1 text-muted">“{trade.complaint}”</p>
                <span className="mt-auto pt-5 font-semibold text-accent group-hover:underline">Start this job</span>
              </Link>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
