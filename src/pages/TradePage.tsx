import { useCallback, useMemo, useReducer, useState } from "react";
import { Link, useParams } from "react-router";
import { Logo } from "../components/Logo";
import { PartList } from "../components/PartList";
import { StepList } from "../components/StepList";
import { fixReducer, initialState, type FixAction, type FixState } from "../fix/fixReducer";
import { Stage } from "../scene/Stage";
import { trades } from "../trades";
import type { Trade } from "../trades/types";

export default function TradePage() {
  const { slug } = useParams();
  const trade = trades.find((t) => t.slug === slug);

  if (!trade) {
    return (
      <main className="mx-auto max-w-5xl p-6">
        <Logo />
        <h1 className="mt-12 text-3xl font-bold">There's no job here</h1>
        <Link to="/" className="mt-4 inline-block font-semibold text-accent underline">
          See all jobs
        </Link>
      </main>
    );
  }
  // The key gives each job its own fresh state.
  return <Job key={trade.id} trade={trade} />;
}

const FEEDBACK_STYLE = { good: "border-done", hint: "border-accent" };

function Job({ trade }: { trade: Trade }) {
  const reducer = useCallback((state: FixState, action: FixAction) => fixReducer(trade, state, action), [trade]);
  const [state, dispatch] = useReducer(reducer, initialState);
  const total = trade.interactions.length;
  const finished = state.done === total;

  const [apart, setApart] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const pieces = useMemo(() => trade.parts.filter((p) => !p.passive), [trade]);
  const pickedPart = pieces.find((p) => p.id === picked);

  const [loading, setLoading] = useState(trade.model !== undefined);
  const onReady = useCallback(() => setLoading(false), []);

  let message = state.feedback?.text ?? "Drag to look around. Tap a part to work on it.";
  if (apart) message = pickedPart ? (pickedPart.about ?? pickedPart.label) : "Tap any piece to see what it is.";
  if (loading) message = "Loading the 3D model…";

  return (
    <div className="flex min-h-dvh flex-col lg:h-dvh">
      <title>{`${trade.job} | Recivo 3D`}</title>
      <header className="flex items-center justify-between border-b border-line bg-panel px-4 py-3 lg:px-6">
        <Logo />
        <Link to="/" className="py-2 font-semibold text-accent hover:underline">
          All jobs
        </Link>
      </header>

      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <section
          aria-label="3D view"
          className="relative h-[56svh] touch-none select-none lg:h-auto lg:min-w-0 lg:flex-1"
        >
          <Stage
            trade={trade}
            done={state.done}
            dispatch={dispatch}
            apart={apart}
            picked={picked}
            onPick={setPicked}
            onReady={onReady}
          />
          {trade.apartView && (
            <button
              type="button"
              aria-pressed={apart}
              onClick={() => {
                setApart(!apart);
                setPicked(null);
              }}
              className="absolute top-4 left-4 min-h-10 rounded-md border border-line bg-panel px-4 text-sm font-semibold shadow-sm hover:border-accent"
            >
              {apart ? "Put it back together" : "Take it apart"}
            </button>
          )}
          <p
            role="status"
            className={`pointer-events-none absolute bottom-4 left-4 max-w-[min(26rem,calc(100%-2rem))] rounded-lg border-l-4 bg-panel px-4 py-3 shadow-sm ${
              state.feedback && !apart && !loading ? FEEDBACK_STYLE[state.feedback.kind] : "border-line"
            }`}
          >
            {message}
          </p>
        </section>

        <main className="flex flex-col border-line bg-panel p-4 max-lg:border-t lg:w-90 lg:overflow-y-auto lg:border-l lg:p-6">
          <h1 className="text-2xl font-bold tracking-tight">{trade.job}</h1>
          <p className="mt-1 text-muted">“{trade.complaint}”</p>

          {apart ? (
            <>
              <p className="mt-5 text-sm text-muted">{pieces.length} pieces. Pick one to see it up close.</p>
              <div className="-mx-3 mt-3">
                <PartList parts={pieces} picked={picked} onPick={setPicked} />
              </div>
            </>
          ) : (
            <>
              <div className="mt-5 flex items-center gap-3 text-sm text-muted tabular-nums">
                <progress
                  aria-label="Steps done"
                  value={state.done}
                  max={total}
                  className="h-1.5 flex-1 appearance-none overflow-hidden rounded-full [&::-moz-progress-bar]:bg-done [&::-webkit-progress-bar]:bg-line [&::-webkit-progress-value]:bg-done"
                />
                {state.done} of {total}
              </div>

              <div className="-mx-3 mt-4">
                <StepList steps={trade.interactions} done={state.done} onDoStep={() => dispatch({ type: "doStep" })} />
              </div>

              {finished && (
                <div className="mt-4 border-t border-line pt-4">
                  <p className="text-lg font-semibold text-done">{trade.fixed}</p>
                  <Link
                    to="/"
                    className="mt-3 inline-flex min-h-10 items-center rounded-md bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-dark"
                  >
                    Pick another job
                  </Link>
                </div>
              )}

              {state.done > 0 && (
                <button
                  type="button"
                  onClick={() => dispatch({ type: "reset" })}
                  className="mt-4 min-h-10 self-start text-sm font-semibold text-accent hover:underline"
                >
                  Start over
                </button>
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
