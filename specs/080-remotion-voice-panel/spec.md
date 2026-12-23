# Spec 080: the Voice panel of a Remotion film

**Status**: approved by the owner 2026-12-23 ("ok xử lý phần này đi") · **Level**: Nhẹ

## Why
On a Remotion film that also has a `lines.json` (what-if-it-rained-upward), the Voice panel showed the page-film tools:
▶ played `voices/<line>.wav`, which a Remotion film does not have, so there was no sound; changing the voice to
am_liam ran the page-film voice command, which cannot read a Remotion film, so nothing changed.

## User story (P1)
The owner listens to each line of a Remotion film's narration and asks for another voice or speed from the panel.

**Acceptance**
1. Each line's ▶ plays its own part of `public/voice.wav`, found from the word marks (`episode/words.json`).
2. Choosing a voice or speed (with ▶ Listen for a sample) offers "Send to Claude" while the Voice step waits for review:
   it sends the review back with a note naming the voice and speed; Claude reads the film again the Remotion way.
3. Page-film tools (Save say, Save tone, Remake line) are not shown for a Remotion film.
4. The "Done so far" Voice tab of a Remotion film shows its voice track even when a `lines.json` exists.

## Success criteria
- SC-001 On what-if-it-rained-upward, all 28 lines get a time range from the word marks (28/28, 155/155 words).
- SC-002 UI tests pass; the panel is checked in the browser by the owner.

## Plan and tasks
- [x] T1 `donesofar.py`: a Remotion film with `public/voice.wav` gets the Remotion voice section first.
- [x] T2 `web/app.js`: `editRmVoice` (per-line ▶ from the track, voice/speed + Listen, "Send to Claude" = revise note).
- [x] T3 check line timing on the real film (SC-001), run the UI tests.
