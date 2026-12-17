# recivo-3d--prototype

Practise repair jobs in 3D: find the fault, take out the bad part, fit a new one.
Jobs so far: a leaking kitchen sink, a damaged roof sheet, and a cracked phone that won't turn on.

Plumbing has a full 3D model: every pipe, nut, washer and screw is its own piece, and "Take it apart" spreads them out.
So does phone repair, down to the chips, cables and cameras. Its glass is smashed and its battery has burnt and swollen.
Roofing still uses plain shapes drawn in code.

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
| `blender/` | Scripts that build the 3D model, piece by piece |
| `src/pages/` | Home and the job page |
| `src/styles.css` | All colours and the font |

## Add a job

1. Copy a file in `src/trades/` and change its parts and steps.
2. Add it to the list in `src/trades/index.ts`.
3. Add a small drawing for its card in `src/pages/Home.tsx`.

## 3D models

`blender/plumbing.py` builds the sink. `npm run models` runs it and writes `public/models/sink.glb` and
`src/trades/plumbing.pieces.json` (names, positions, descriptions). Don't edit the JSON by hand.
It also saves `blender/build/sink.blend`, which isn't committed, so you can open the sink in Blender.

`blender/phone.py` builds the phone the same way: `npm run models phone` writes `phone.glb` and `phone.pieces.json`.
Its measurements, materials, artwork and list of pieces are in `blender/phone_kit/`. The artwork (screen, circuit
board, labels) is painted by `textures.py` the first time, into `blender/build/`. Delete `phone_textures` there to repaint it.

Each object in the model is named after its part id in the trade file (`slip_nut_1`, `j_bend`). To give another
job a model, write a script like `plumbing.py`, then set `model` on the trade and use `shape: { kind: "model" }`.

Lighting comes from `public/hdr/interior.exr`, by Greg Zaal (Poly Haven), CC0.
