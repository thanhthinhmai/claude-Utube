# Contract: CLI

Exit codes follow `specs/044-remotion-engine/contracts/cli.md`: 0 ok · 1 check failed · 2 bad input · 3 GPU missing (software fallback) · 4 not installed · 5 gate.

## `sh bin/studio remotion camboard <film> [--from F --to F] [--stills S1,S5] [--scale 0.5]`
- Renders the `<Id>Cam` composition on the GPU to `out/camboard.mp4` (the film's length, no audio), or, with `--stills`, one PNG per named shot at its key frame to `out/camboard/S#.png`.
- A film without `withCam` gets exit 2: "this film has no 3D camera (withCam in index.tsx)".
- It is not gated by review points: the board is a planning tool.

## `sh bin/studio remotion camcheck <film> [--shots S1,S2] [--json]`
1. Renders `<Id>CamData` (job `camdata`) to `out/camera.json`, or reuses it when the film hash is unchanged.
2. Probe rules: `cam_inside_wall`, `cam_reverse`, `cam_jump`, `cam_orbit` (> 30°), `cam_room_turn` (> 10°), `card_flip`.
3. Edge rule `cam_edge_empty` on stills of `<Id>CamEdge` (the film drawn on a magenta key background, `#FF00FF`, with no looks, grain or vignette) at the first, middle and last frame of each 3D-camera shot, half size, in `.check/camedge/`: a shot fails when more than 1 % of the 24 px edge band (at 1080p) is the key colour. The raw video is not used: vignetted dark corners read as empty against a dark background.
4. Writes `.check/camera.json` and prints one line per problem: `✗ S12 cam_orbit 41° round card 2 at frame 37 — shorten the orbit or split the shot`.
5. Exit 0 when clean, 1 with problems, 2 when the film has no 3D camera.

Not a render gate in this feature; the film-make flow runs it before `render`. Exceptions per shot: `qc except <film> S12 cam_orbit --reason …` (user only, as with the other camera rules).

## `render.mjs` job kind `camdata`
`{"kind": "camdata", "out": "<path>"}`: renders frame 0 of `<Id>CamData` with `onBrowserLog`, joins the chunks in order, validates the JSON and writes it to `out`. It fails (exit ≠ 0) when chunks are missing.

## Changes to existing commands
- `remotion build|render|fix|state|status`: the kit hash of a film counts `kit/cam/**` only when the film's `episode/*.ts(x)` import `engine/cam`. Old films keep their hash.
- `remotion new <film> --template bright-life`: the new film has the 3D camera on (from the template's `index.tsx`).
