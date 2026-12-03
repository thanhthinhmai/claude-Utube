# Animatic of an After Effects film (specs/035)

Between Voice and Sound, an AE film stops at the **Animatic**: a quarter-size draft with the real voice, a timeline of
shots and lines, the silence of the narration (the film check's number, limit 20%), per-shot fit suggestions, and pinned
notes. The final render waits until the animatic is approved.

## One source for shot lengths: `timing.json`

- `films/<film>/timing.json` holds the frames of each shot (`{version 1, fps, frames {S1: 75, …}, history, origin}`).
  `tools/filmcheck/timing.py` reads and writes it under `timing.lock`; a change moves `narration.json`'s line starts
  with their shots.
- The bundle carries it as `data/timing.json`. Film code reads a shot length with `CU.shotFrames("S2")`, which is
  `undefined` when the film has no timing.json yet:

  ```js
  CU.shot2 = function () { var n = CU.shotFrames("S2") || 117; var c = CU.comp("S2", n / CU.FPS); … };
  ```

- A new AE film never keeps its own list of lengths in `mix.py` or the jsx: read `timing.json` (Python) or
  `CU.shotFrames` (jsx).
- Each build writes `keys_<proj>.json` (every keyframed property per shot, `CU.keyScan`), so a suggestion that cuts a
  shot can say which motions it drops or squeezes.

## Moving an old film

The first whole build of a film without `timing.json` (`ae build`, `ae draft`, `ae render`) writes it from the real
shot lengths that build measured; `origin` is that state. Then make the film read it:

1. jsx: after the film's own list, overwrite it from `CU.shotFrames`. For `films/ae-sleepless-test/ae/shots.jsx`:

   ```js
   CU.FR = [75, 117, 83, 48, 78, 120, 138, 108, 90];   // frames per shot, 30 fps, before the film had timing.json
   (function () { var i, n; for (i = 0; i < CU.FR.length; i++) { n = CU.shotFrames("S" + (i + 1)); if (n) { CU.FR[i] = n; } } })();
   ```

2. Python (a film's own `mix.py`): read `FRAMES` from `timing.json` when it is there. For
   `films/ae-sleepless-test/mix.py.orig`:

   ```python
   FRAMES = [75, 117, 83, 48, 78, 120, 138, 108, 90]          # before the film had timing.json (specs/035)
   try:
       import json as _json
       _t = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "timing.json")))["frames"]
       FRAMES = [_t[f"S{i + 1}"] for i in range(len(FRAMES))]
   except (OSError, ValueError, KeyError):
       pass
   ```

The files before this change are kept next to them as `*.pre035`.

## The draft, the fit and the review

1. `sh bin/studio animatic start <film>` (writes timing.json from film.json when the film has none), then
   `sh bin/studio ae draft <film> [--shots S2,S6]`: AE builds the shots at quarter size with draft settings, each
   shot becomes `animatic/shots/S#.mp4`, and the draft is those segments back to back with the voice laid on from
   narration.json. `--shots` builds those shots and every shot whose length changed; the others keep their frames.
   It refuses (exit 3) until the voice is approved.
2. `sh bin/studio animatic fit <film>`: the silence of the narration (limit 20%) and one suggestion per shot: the shot
   ends 0.25 s after its last word and its first line starts at the cut (not the film's first shot). `animatic accept
   <film> S2 S6 | --all --base <b>`, `skip <film> S9 --base <b>`, `undo <film> --base <b>` change timing.json (with up
   to 50 steps of history) and move the line starts in narration.json; then build the changed shots again.
3. With the animatic point on, `review request --kind animatic`: the customer watches the draft, accepts suggestions
   and approves on the job page. Over the silence limit, only the customer may approve "anyway" (a tick on the page);
   a film job never passes `--anyway` and never approves the animatic itself.

## What If films: Board before, Motion during (specs/045)

- In a film with `film.json` `method: "whatif"` the order is Script → Cast → Camera → **Board** → Voice → Animatic →
  Sound. The Board is one still key frame of every shot on its real Blender background, before any motion:
  `sh bin/studio board build <film> [S#…]`, Claude checks the 11 items (`board check <film> S# --item … --pass|--fail`,
  traps in `tools/ae/TRAPS.md`), fixes until no blocking item fails, then `board send`; the user approves on the
  app. `voice make` (and so the draft) waits for the approved Board.
- **Motion**: `sh bin/studio animatic motion <film>` measures the draft (gray 320×180, 30 fps, mean brightness change
  between neighbouring frames) → `animatic/motion.json`, and the animatic page shows it as the Motion column (each
  shot's mean, weak shots marked). Gate (the user's rule, from snowed-in v3 and draw-real v2): mean > 4, still frames
  (< 0.3) ≤ 2 %, median of the shot means ≥ 3, weak shots (< 1.5) ≤ 5 %. A gated film cannot send the Animatic for
  review until the draft passes; only the user may waive it (`qc except <film> '*' motion`). The same numbers block
  at `qc motion` (tier 4) on the master, with −14 ± 1 LUFS and true peak ≤ −1 dBTP.

## After the approval

- `ae render` waits for the approval and builds every shot from timing.json, so the final film has the draft's
  lengths (shots.json within one frame of `timing.bounds`).
- The mix reads narration.json as it is now (the line starts moved with their shots): never keep the old starts in a
  film's own mix script.
