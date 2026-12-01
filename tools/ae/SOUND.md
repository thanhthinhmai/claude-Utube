# The sound of an After Effects film (specs/037)

Sound effects are not written into a `mix.py` any more. After the Animatic is approved, Claude writes a **sound
plan** with commands, one cue per sound; the studio finds each sound in the library, times it from the shot's
keyframes and mixes `out/mix.wav`. When a shot's length changes at the Animatic, every time follows by itself.

## What to read first

- `SCRIPT.md`: what happens in each paragraph.
- `animatic/keys.json`: the motions of each shot, `{shot: [{layer, prop, t0, t1}]}` in seconds within the shot. A
  motion is named `Layer · Prop`, for example `Hand R · Rotation`.
- the style's `sound.sfx` (from `learn sfx`; read from the film's `kit/template.json` or `my-styles/<film.json → style>/template.json`): sounds per minute, gain against the
  voice, which actions get a sound, chosen silences, how sounds end at a cut. Follow its numbers. `actions` are sounds
  both classifiers heard in the style's videos; `hints` only one did, and are often wrong: use a hint only when the
  picture has that sound. Either way the picture decides what sounds: a sound the style uses but the shot does not
  show is left out. Without `sound.sfx` the defaults are 12 sounds a minute at most, −6 dB against the voice, point
  sounds fade at the cut, whole-shot sounds stop hard.

## One cue per sound

```sh
sh bin/studio sound cue add <film> S2 --action "window breaks" --query "glass window shatter" --cat GLASS \
   --motion "Window · Scale" [--edge start|end] [--offset-f 2]
sh bin/studio sound cue add <film> S1 --action "eyes pop open" --query "cartoon pop" --line l01 --word window
sh bin/studio sound cue add <film> S5 --action "a beat later" --query "watch ding" --at 0.6     # share of the shot
sh bin/studio sound cue add <film> S5 --action "a beat later" --query "watch ding" --at 0.6 --entry s:1a2b3c4d5e6f   # a sound picked from `sound lib search`
sh bin/studio sound cue add <film> S3 --action "office fish tank" --query "aquarium bubbles loop" --cat WATER --span
sh bin/studio sound silence add <film> S4 --line l05 --word silent --len 0.6 --db -57
```

- Motion names are `<layer> · <property>` from `animatic/keys.json` (read the file for the
  names). A character rig's moves go by the character and its control: `B s1 hero · HR` (right hand), `HL`, `FR`, `FL`
  (feet), `crouch`, `lean`; a layer inside a precomp is `B s1 hero › Arm · Rotation`.
- Every named motion worth hearing gets one cue anchored to it (`--motion`). A hit, a pop, a swoosh lands on the
  motion's start; a landing or a stop on its end (`--edge end`).
- `--line/--word` for a sound tied to what the narrator says ("the window breaks"); `--at` only when no motion or
  word fits; `--span` for a background that lasts the whole shot (it stops at the cut).
- A chosen silence is a moment where everything drops away (the narrator says "…goes silent"); the voice stays.
  `sound silence add --line l05 --word w` starts it when that word ends.
- Queries are short English words the way sound libraries name files: material + action (`glass shatter`,
  `sneaker step gym`, `crowd cheer small`, `paper scribble pencil`). `--cat` is a UCS category (GLASS, WATER,
  FOOTSTEPS, CROWDS, WHOOSHES, CARTOON, UI, PAPER…).
- A shot the user turned off (`sound shot off <film> S5`; `sound plan` shows `· sound off`) gets no sound effects:
  `cue add` there is refused (code 5). Leave it off unless the user turns it back on (`sound shot on`). Its old
  cues stay as `off` and come back when it is on. Voice, music and silences are not touched.
- Do not stack sounds closer than 0.2 s; the studio drops the extra ones ("too dense").
- `--gain` (dB against the voice) only when the style asks for it; `--cut hard|fade|over [--fade s]` when a sound must
  end differently at the cut (hard: stops dead on the cut, like a crowd cut off).

Then `sh bin/studio sound mix <film>` (prints `cues P placed · D dropped · M missing`) and `sound plan <film>` to
read what happened. A `missing` cue found nothing: try other words once; if it is still missing, leave it — the
studio never puts a made-up sound in its place. A `dropped` cue says why.

## Two rules for What If films (specs/045)

In a film with `film.json` `"method": "whatif"`:
- **A sound for a word comes 4–6 frames after the word ends** (default 5), not on it: the ear hears the word first,
  then the thing. `cue add --line l03 --word crash` is placed at the end of "crash" + 5 frames;
  `--offset-f` does not apply here; a cue's `offset_frames` (4–6) in `sound/plan.json` picks other frames, and the
  plan shows the frames used as `offset_used`. When the next word starts sooner, the sound
  moves earlier (never onto the next word); with less than 4 frames of room it stays at +4 and the plan says
  `warn: no_gap` — pick another word or accept it. Other films keep the old rule (the word's start + `--offset-f`).
- **The voice is at least 3 dB over the sounds and the music in every word.** `sound mix` measures it on 50 ms
  windows inside each word (voice RMS against sounds + music as they are in the mix, after ducking) and writes
  `sound/mix_report.json` `{words: [{line, word, t, voice_db, bed_db, margin_db}], low, ok}`; it prints
  `voice margin: N từ < 3 dB`. Fix a low word by lowering that cue's `--gain` or moving it off the word.
  This is the studio's own arithmetic on the samples: no model ever hears the mix (the Sonniss rule).

`sh bin/studio sound check <film> [--json]` shows both: every word sound with its frames and `no_gap` warnings, and
the words under 3 dB from the last mix. Exit 0 when every word has 3 dB, 1 when a word is under or no mix was made.

## Music

The film's own `mix.py` (if any) only makes the music: `out/music.wav`, 48 kHz stereo, the length of the film, no
voice and no effects. `sound mix` puts the voice, the music (ducked under the voice) and the effects together.
The music is not ducked or limited in `mix.py`: `sound mix` does that. It also sets one gain for the whole film
from the voice and the music (−14 LUFS, the studio's delivery check) and runs a true-peak limiter at −2.5 dB, so
the AAC copy stays under −1 dB. Do not normalise or limit again in `mix.py`.

### Moving an older film over (done for `ae-sleepless-test`, 2026-11-26)

1. Keep the old full mix: `cp mix.py mix.py.orig`, and copy `out/render.mp4`, `out/mix.wav`, `out/audio.m4a`,
   `<film>.mp4` and `CREDITS` into a backup folder (`sound mix` puts the new sound back on the rendered film).
2. Make `mix.py` music only: run `mix.py.orig` up to the end of the bed (before its ducking line), take the bed
   alone, write `out/music.wav`. Check by ear that no voice or effect is left in it.
3. Remove the effects from the old mix by not carrying them over: each one becomes a cue (`sound cue add`),
   anchored to the motion that makes it (`--motion "<layer> · <prop>"`), to a word, or to the shot.
4. `sound plan <film>`, then `sound mix <film>`; measure the film (`ffmpeg -af ebur128=peak=true`): −14 ± 1 LUFS,
   true peak ≤ −1 dB. Until the Animatic (035) writes `animatic/keys.json`, it is written by hand from the AE keys.

## Sound notes

The owner writes notes per shot (Sound panel in the Mix tab, or the film page). When a fix job or a revise of the
`mix` review sends them to you:
1. `sh STUDIO/bin/studio sound notes show <film>`: the open notes, by shot.
2. Change only the cues of those shots (`sound cue set|rm|add`, `sound shot on|off`), then `sound mix <film>`.
3. Answer every note: `sound notes reply <film> <note> --text "<what you changed>" --done` (or `--open` with the
   reason when you cannot do it). Never approve the mix yourself.

## Licences

Library sounds are Sonniss GDC (the studio owner's films only) or Freesound CC0. The mix writes one CREDITS line
per sound used. Never take a sound from a reference video or from anywhere else.
