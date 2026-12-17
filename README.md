# recivo-3d--prototype

Practise repair jobs in 3D: find the fault, take out the bad part, fit a new one.
Jobs so far: a leaking kitchen sink, a damaged roof sheet, and a phone that won't power on.

This is the base build. Parts are plain shapes drawn in code. There are no 3D models yet.

## Run it

```sh
npm install
npm run dev     # local site
npm test        # fix logic and job data
npm run build   # type check and production build
```

## Where things are

| Path | What it does |
|---|---|
| `src/trades/` | One file per job: its parts, steps and text |
| `src/fix/fixReducer.ts` | Runs the steps in order, and works out where each part is |
| `src/scene/` | The 3D stage, and tap / hold / drag on parts |
| `src/pages/` | Home and the job page |
| `src/styles.css` | All colours and the font |

## Add a job

1. Copy a file in `src/trades/` and change its parts and steps.
2. Add it to the list in `src/trades/index.ts`.
3. Add a small drawing for its card in `src/pages/Home.tsx`.

## Add real models later

Only `src/scene/PartShape.tsx` knows that parts are plain shapes.
Name each object in Blender after its part id (`shutoff_valve`, `new_trap`, `back_cover`), export a GLB,
and have `PartShape` return the object with that name. Steps and fix logic stay the same.
Each object's origin should sit where the part's `position` is.
