# Quickstart: validate 083

1. NVENC probe (owner machine): `sh bin/studio fframes build` (hand build with the new encoder), then
   `sh bin/studio remotion ffcompare coin-flip-ff --frames 30 --bench 6400:6699` → bars pass, ratio ≥ 3×;
   `remotion fix coin-flip-ff S20` → `exact: True`.
2. Default: `sh bin/studio remotion new t083a` → `renderer: fframes (gpu …)`; `cat films/t083a/film.json`.
   With the config pointing to a missing folder (`STUDIO_FF_CONF=/tmp/x.json`): → `renderer: remotion (…)`.
3. Old film unchanged: `sh tests/remotion/run.sh` passes; a film without `renderer` renders on Remotion.
4. Switch: `sh bin/studio remotion renderer t083a remotion` → film.json changes, message about a whole redraw.
5. App: New film → Remotion shows "Renderer: fast (GPU …)"; a film page switch; job page "drawn by fframes · RTX 5060
   · 815 s". `sh tests/ui/run.sh`.
6. Installer (CI): a branch push builds `fframes-win`; the Windows installer holds `resources/ff/ff-manifest.json`;
   on a machine without build tools, after install, `sh bin/studio fframes status` → `program: bundled <v>`, ready.
7. Licences: `python3 desktop/core-build/credits-check.py` passes; no GPL entry in `ff-manifest.json`.
