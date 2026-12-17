# recivo-3d--prototype

Practise repair jobs in 3D: find the fault, take out the bad part, fit a new one.
Jobs so far: a leaking kitchen sink, a leaking roof, and a cracked phone that won't turn on.

All three have full 3D models: you can pick out single pipes, nuts, washers, screws and chips, and "Take it apart"
spreads them out.

## Run it

```sh
npm install
npm run dev     # local site
npm test        # fix logic and job data
npm run build   # type check and production build
npm run models  # rebuild the 3D models (needs Blender 4.2 or newer)
```

## Where things are

| Path | What it does |
|---|---|
| `src/trades/` | One file per job: its parts, steps and text |
| `src/fix/fixReducer.ts` | Runs the steps in order, and works out where each part is |
| `src/scene/` | The 3D stage, and tap / hold / drag on parts |
| `src/scene/Kitchen.tsx` | The rest of the kitchen, built in code |
| `src/scene/Workshop.tsx` | The wall behind the phone bench, built in code |
| `src/scene/finish.ts` | Clear glass and camera lenses, which a model file can't describe |
| `blender/` | Scripts that build the 3D models, piece by piece |
| `src/pages/` | Home and the job page |
| `src/styles.css` | All colours and the font |

## Add a job

1. Copy a file in `src/trades/` and change its parts and steps.
2. Add it to the list in `src/trades/index.ts`.
3. Add a small drawing for its card in `src/pages/Home.tsx`.

## 3D models

| Script | Model | Pieces (names, positions, descriptions) |
|---|---|---|
| `blender/plumbing.py` | `public/models/sink.glb` | `src/trades/plumbing.pieces.json` |
| `blender/roofing.py` | `public/models/roof.glb` | `src/trades/roofing.pieces.json` |
| `blender/phone.py` | `public/models/phone.glb` | `src/trades/phone.pieces.json` |

`npm run models` rebuilds them all. For just one, add its name: `npm run models -- sink`, `roof` or `phone`.
Don't edit the JSON files by hand. The scripts also save `.blend` files in `blender/build/`, which aren't committed,
so you can open the models in Blender. `blender/kit.py` holds the shared tools (threads, screws, pipes, materials).

The phone is drawn in millimetres and has its own tools. Its measurements, materials, artwork and list of pieces are in `blender/phone_kit/`. The artwork (screen, circuit
board, labels) is painted by `textures.py` the first time, into `blender/build/`. Delete `phone_textures` there to repaint it.

Each object in the model is named after its part id in the trade file (`slip_nut_1`, `j_bend`). To give another
job a model, write a script like `plumbing.py`, then set `model` on the trade and use `shape: { kind: "model" }`.
`place` on the trade picks the lighting and surroundings (`LIGHT` in `src/scene/Stage.tsx`).

Lighting comes from the photos in `public/hdr/`, by Greg Zaal (Poly Haven), CC0.
