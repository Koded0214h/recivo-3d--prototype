import { useEffect, useRef } from "react";
import type { Interaction } from "../trades/types";

type Props = { steps: Interaction[]; done: number; onDoStep: () => void };

export function StepList({ steps, done, onDoStep }: Props) {
  const current = useRef<HTMLLIElement>(null);
  // Keep the current step in sight in a long job. On phones the list is below the stage, so leave the page still.
  useEffect(() => {
    if (done && matchMedia("(min-width: 64rem)").matches) current.current?.scrollIntoView({ block: "nearest" });
  }, [done]);

  return (
    <ol>
      {steps.map((step, i) => {
        const isDone = i < done;
        const isCurrent = i === done;
        return (
          <li
            key={step.id}
            ref={isCurrent ? current : undefined}
            aria-current={isCurrent ? "step" : undefined}
            className={`flex gap-3 rounded-lg px-3 py-2.5 ${isCurrent ? "bg-accent-tint" : ""}`}
          >
            <span
              aria-hidden
              className={`mt-px grid size-6 shrink-0 place-items-center rounded-full text-sm font-semibold ${
                isDone ? "bg-done text-white" : isCurrent ? "bg-accent text-white" : "border border-line text-muted"
              }`}
            >
              {isDone ? "✓" : i + 1}
            </span>
            <div className="min-w-0">
              <p className={isCurrent ? "font-semibold" : "text-muted"}>
                {step.label}
                {isDone && <span className="sr-only"> (done)</span>}
              </p>
              {isCurrent && (
                <>
                  <p className="mt-1 text-sm text-muted">{step.hint}</p>
                  <button
                    type="button"
                    onClick={onDoStep}
                    className="mt-3 min-h-10 rounded-md bg-accent px-4 text-sm font-semibold text-white hover:bg-accent-dark"
                  >
                    Do this step
                  </button>
                </>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
