# Quickstart: validate the Remotion Board

1. `sh bin/studio points coin-flip on board`
2. `time sh bin/studio board build coin-flip --chapter C01` → 60 strips in ≤ 5 min (SC-001); `board/S20.jpg` shows 5 frames.
3. Touch one shot (e.g. S20 in k01.tsx) → `board build coin-flip` redraws only S20 (< 1 min).
4. Touch a shared part (`Bed`) → `board build coin-flip` lists every shot that calls `Bed` (compare `remotion uses coin-flip Bed`, SC-005).
5. Restore `plan/before-p1fix/` in a scratch copy, build, check: contact/cause/task/place fail on the known shots (SC-002).
6. `board check` all → `board send` → app shows the Board under the film's Board tab; pin a note → "Send notes to Claude" → job rebuilds only the noted shots, no video (SC-003).
7. `remotion fix coin-flip S20` refuses before approval; works after (FR-009).
8. A film without `board` renders as before (`tests/remotion/run.sh`, SC-006).
