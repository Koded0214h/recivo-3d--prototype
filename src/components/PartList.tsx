import { useEffect, useRef } from "react";
import type { Part } from "../trades/types";

type Props = { parts: Part[]; picked: string | null; onPick: (id: string) => void };

/** Every piece by name. Picking one moves the camera to it. */
export function PartList({ parts, picked, onPick }: Props) {
  const current = useRef<HTMLLIElement>(null);
  // Keep the list in step when a piece is picked on the stage.
  useEffect(() => {
    void current.current?.scrollIntoView({ block: "nearest" });
  }, [picked]);

  const groups = [...new Set(parts.map((p) => p.group ?? "Parts"))];

  return groups.map((group) => (
    <section key={group} className="mt-5">
      <h2 className="px-3 font-bold">{group}</h2>
      <ul className="mt-1">
        {parts
          .filter((p) => (p.group ?? "Parts") === group)
          .map((part) => {
            const isPicked = part.id === picked;
            return (
              <li key={part.id} ref={isPicked ? current : undefined}>
                <button
                  type="button"
                  aria-pressed={isPicked}
                  onClick={() => onPick(part.id)}
                  className={`w-full rounded-lg px-3 py-1.5 text-left ${isPicked ? "bg-accent-tint font-semibold" : "hover:bg-page"}`}
                >
                  {part.label}
                  {isPicked && part.about && (
                    <span className="mt-0.5 block text-sm font-normal text-muted">{part.about}</span>
                  )}
                </button>
              </li>
            );
          })}
      </ul>
    </section>
  ));
}
