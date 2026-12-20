# Quickstart: validating wave 1

## Prerequisites
- The app is running: `sh bin/studio app start --web-port 8791`.
- The GPU renders (`sh bin/studio status` shows the GPU line).
- `deps remotion` is installed.
- No other render is running: `pgrep -af "[c]li.py (render|fix|part)"` prints nothing.

## 1. Old films do not change (FR-007, SC-007)
```sh
sh tests/remotion/run.sh && sh tests/filmcheck/run.sh && sh tests/ui/run.sh && sh tests/run.sh && sh tests/online/run.sh
```
Expected: every suite passes with no edits to existing tests, except where 075 code moved into `picapprove.py`. The imports may change there, but the assertions stay the same.

## 2. Design on a small film (US1)
```sh
sh bin/studio remotion new wf-demo --template whatif-classic
sh bin/studio remotion workflow on wf-demo
sh bin/studio design suggest wf-demo --write
sh bin/studio design build wf-demo
sh bin/studio design status wf-demo
```
Expected:
- Three groups appear, each with sheets and "used in N shots".
- The stills are under `films/wf-demo/design/`.
- Running `design build` again prints `= unchanged` for every sheet.

Then on the app (throwaway studio, port 18850):
1. Pin a note on a set and click "Send notes to Claude".
2. Claude edits that set. Only that sheet is redrawn, and Cast and Props keep their state (SC-004).
3. Approve all three groups. The step bar shows Design approved and Board open.

## 3. Approval survives a no-op edit (FR-006)
1. Add a comment line to a set file.
2. Run `design build wf-demo`.
3. Expected: `sets: approved (carried, pictures match)`.

## 4. Part video and master from parts (US2, FR-024–026)
```sh
sh bin/studio board parts wf-demo --propose --write
# approve board@P1 on the app
sh bin/studio remotion part wf-demo P1
```
Expected:
- `out/parts/P1.mp4` exists, its frame count equals the part's range, and it has sound.
- A second run with a change writes `P1.prev.mp4`.
- `remotion part wf-demo P2` exits 1 with "Board of P2 is not approved".
- When every part video is approved, `remotion master wf-demo --from-parts` writes `out/wf-demo-final.mp4`, its frames equal the timeline, and it takes under 30 min for coin-flip (SC-008).

## 5. Move coin-flip to the app (FR-028, FR-030, SC-002, SC-003)
```sh
sh bin/studio remotion workflow on coin-flip --from coin-flip-sheet --map Characters=cast,Sets=sets --parts propose
sh bin/studio job adopt $(cat films/coin-flip/.job)          # prints the plan
sh bin/studio job adopt $(cat films/coin-flip/.job) --yes    # only after the owner says yes
```
Expected:
- Design cast and sets are approved (carried) for every sheet whose picture matches. Props are ready.
- The job page on the app shows the 9 steps.
- "Send notes to Claude" on Design is handled by the app worker, not the chat.

## 6. Real pilot
1. Owner: approve Props.
2. Board C01: notes, then approve.
3. `remotion part coin-flip C01`: watch it with sound, add notes, fix, approve.

Record the timings for SC-006.
