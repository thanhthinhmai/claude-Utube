# Research: 067 follow a reference

## R1 Captions from YouTube
- **Decision**: yt-dlp Python API (already in `deps learn --extra`, `sl/fetch.py`), `skip_download`, `writesubtitles` + `writeautomaticsub`, `subtitlesformat: vtt`, language = the reference's Whisper language (from `words.json`/`video.json`) else `en`; prefer `subtitles` over `automatic_captions` from `extract_info`. Saved raw to `profile/<v>/captions.<lang>.vtt` (in `references/`, not in git).
- **Rationale**: no new dependency; works without the video file; manual captions carry the uploader's exact words and the `[music]`-style markers the owner pasted by hand.
- **Rolling auto captions**: YouTube auto VTT repeats the previous line in each cue and has `<c>` word timing tags; merge by stripping tags and dropping text already emitted (longest overlap of the tail).
- **Alternatives**: `youtube-transcript-api` (new dep, no format choice) rejected; Whisper only (no markers) kept as fallback.

## R2 Aligning sentences on Whisper words
- **Decision**: normalise words (lowercase, strip punctuation, numbers as digits), walk caption sentences in order and match their word sequence against `words.json` with `difflib.SequenceMatcher` on a sliding window around the caption time (±10 s); start = first matched word's start, end = last matched word's end; < 50 % of words matched → keep caption times, `aligned: false`.
- **Rationale**: Whisper times are word-accurate (99 % of starts within 0.1 s between runs, spec 066); caption cues are 2–5 s chunks.
- **Markers**: time = the cue's start (markers have no words); a marker inside a sentence keeps the cue time.

## R3 Lines per shot
- **Decision**: a sentence belongs to the shot holding the largest share of its time; it is also listed (`also`) in the other shots it overlaps by ≥ 0.3 s. Markers go to the shot containing their time. Output `profile/<v>/lines.json` keyed by shot id (`profile/<v>/shots.json` ids).
- **Replaces** `linemap.py` (which spread text by characters and used ±1.5 s).

## R4 Camera generation
- **Decision**: `episode.json → follow: {set, shots: {S1: {ref: "v01:S028"}, ...}, override: {S13: {px, py, why}}}`; generator writes `episode/follow.tsx` exporting `FOLLOW: Record<shotId, Mv>` and `followShot(id, draw)`; kit `follow.tsx` holds `easeRef` (cubic Hermite through the measured quarters, smoothstep fallback) and `FollowMove` (log zoom `z0*(z1/z0)^u`, pull start `1/(1−p)`, drift = −measured, small float `fl`). Numbers come from `learn camera` (`profile/<v>/camera.json`, per shot `move, zoom_pct, ease, drift_px, reliable`).
- **Rationale**: exactly the hand-tuned code of ifn-follow (SC-002 compares against it); additive kit module, so old films are frame-identical.
- **Unreliable**: `reliable: false` in the measurement → the generator refuses that shot unless an override with `why` exists (FR-008).

## R5 Compare / strip / sbs
- **Decision**: `compare` renders nothing; it cuts the film's shot clips from `out/<slug>-final.mp4` (or `-raw`) by `timeline.json`, measures each with `camtrack.measure` (same tracker as the reference), and compares with the reference shot: move equal, |Δzoom| ≤ 1 point, |Δease| ≤ 0.10 per quarter, drift same sign when |drift| > 15 px. `strip` draws film frames on the CPU (`engine` stills) beside reference frames from the reference video at the same share of the shot. `sbs` = ffmpeg hstack of reference clips (concat of the followed shots) and the film, label bar drawn with Pillow (as `sbs.py`).
- **Rationale**: same measuring tool on both sides → the hand `compare.py` verdicts (SC-003).

## R6 Shot words and key actions
- **Decision**: `episode/shot-words.json` `{S1: [{w, n, f}]}` (f = frame in shot, n = occurrence) written after `wi plan` (timeline + words exist) and by `remotion words <film>`; `.md` beside it for briefs. `episode.json → keys: {S4: [{word: "hand", n: 1, frame: 9, what: "stack up"}]}`. Rule `rm_key_word` in `plancheck` for Remotion films: frame − word_frame ∈ [0, 4] else error with "move the key pose to frame N" (N = word frame + 2). Declared word not in the shot's words → error `rm_key_word_missing`.
- **Exemption**: per shot by the owner only, as other plan rules (`qc except`).

## R7 Sound suggestion
- **Decision**: setting of a reference shot = `profile/sets.json` (set → shot ids) when present, else the shot itself; events from `profile/<v>/sfx.json` (`trust` sure/likely, `label`), silences, caption markers from `lines.json`; density = sure events / setting seconds × 60; library match by label words against the names and prompts of `$STUDIO_DATA/remotion/sfx` clips and `episode.json sound.clips` (no audio read). Output `out/sound-suggest.json` + printed table + "to make: N".

## R8 App store push/pull
- **Decision**: store discovery: (1) `--dir`; (2) the local app (`app_film`, as `shot_film`); (3) on WSL, `wsl.exe -l -q` lists `ClaudeUtube` → the store is read through `wsl.exe -d ClaudeUtube -u studio -- …` (owner id from `accounts/*/films/<f>` existing, newest owner if several). File transfer by tar streams; checksums by `md5sum` on both sides.
- **Sync record** `.sync.json` in the app copy: `{at, by: "push"|"pull", files: {relpath: md5}}` over `episode/**`, `public/*.json`, `shot-notes.json`, `<f>.mp4`. Push refuses when any app file's md5 differs from the record (changed on the app side) or a note is newer than the record; first push with no record compares app `episode/` with the project and refuses on any difference unless the project files equal the app's.
- **Pull**: copies app-changed code files into `films/<f>/episode/` (project versions to `films/<f>/.pulled/<time>/`), app video to `out/<slug>-final.mp4` (old one detached first, hard-link rule), writes the record.
- **Push**: app `<f>.mp4` → `<f>.prev.mp4` and `shots.json` → `shots.prev.json` only if the app video differs from the new one; copies video (via temp + rename), `shots.json`, `episode/`, `public/`; verifies md5; writes the record. Excludes `.rm`, `.job*`, `out/`, locks, notes.
- **Rationale**: the incident (SC-004) is a first push after an app job: the record-less rule (compare app `episode/` with project) catches it.
