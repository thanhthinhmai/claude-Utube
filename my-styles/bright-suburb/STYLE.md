# Bright Suburb Hypothetical — Style Prompt

> Long second-person "what if" stories acted by sphere-headed toy figures in clean, softly lit rooms of an everyday suburb: a yellow-clad hero, a colour-coded cast, huge instanced crowds, glowing labels floating in the room, and an eased 2D push on every shot that fills the whole shot.
> References (grammar only): soft-shaded 3D explainer animation with a single universal character rig; toy-like architectural sets, many of them frontal stage flats; narrated hypothetical stories. Copy no character, set, line, title or music, and never name a source in a film.

## 1. Essence, and what it is not

- One rig for everyone: a glossy, very dark ink-violet sphere head with no neck, nose or ears on a matte tube body, thin straight capsule limbs, mitten hands with a separate thumb, white sneakers [bằng chứng: visual-042 §1.1, §1.2; v01/shot-strips/S110.jpg, v12/shot-strips/S218.jpg].
- The hero always wears yellow (hoodie, or a yellow-toned version of any uniform or suit) and is the only yellow figure in a scene; yellow is a small area (a strong yellow palette entry in 9.3 % of shots) [bằng chứng: visual-042 §1.7; v*/shots.json → palette].
- Bright, mid-high key, low contrast, near-neutral ground: frame luma p50 0.52, per-shot chroma 0.037; colour comes from small accents [bằng chứng: summary.json → luma_p50; visual-042 §3.1, §3.3].
- Every shot moves: a centred 2D push of about 3.2 %/s eased over the whole shot, hard cuts about every 3.1 s; wide is the main scale [bằng chứng: camera-042 §1, §5, §6; visual-042 §4.1].
- Graphics live in the room: floating neon tags, word-by-word speech bubbles, phone and paper inserts held by a mitten, a few full-frame fact cards [bằng chứng: visual-042 §5.1–5.5].
- **Not** a dark mood piece (night is a scene, a blue-violet grade that stays readable, not the look), **not** a side-on 2D cartoon (frontal stage flats sit beside real-perspective box rooms, and the figures are round), **not** a glossy photoreal render (flat fills, one soft gradient), **not** a parallax travelling film (camera moves are flat 2D zooms and slides) [bằng chứng: visual-042 §2.4, §3.4; camera-042 §5].

## 2. Materials & rendering

- Soft-shaded, illustrated 3D: flat fills with gentle gradients, soft window-light patches and light shafts on floors and walls, warm lamp pools at night, contact shadows, a soft vignette on most frames [bằng chứng: visual-042 §2.7; v03/shot-strips/S001.jpg, v05/shot-strips/S169.jpg].
- Line: a thin, even dark line on figures and set edges (darker shade of the fill, ≈ 1.5–2 px at 720p); the head has no ink line, only a brown-grey rim and one soft specular highlight [bằng chứng: corrections.md → #9; visual-042 §1.1; rig-measure.json → figures].
- Faces are flat 2D marks on the sphere: two large white eyes with small dark pupils, thin light brows, a small line mouth that opens into a D shape with a red inside, teeth in a big grin, pink blush ovals, blue tear drops, round white glasses for elders. The face slides toward the facing direction; from behind the head is a blank ball, and in over-the-shoulder shots the near head is a blank dark disc filling ¼–⅓ of the frame [bằng chứng: visual-042 §1.3, §1.4; v05/shot-strips/S070.jpg, v10/shot-strips/S123.jpg].
- The head changes colour to act: it drains to grey or grey-blue for shock or dread and flushes red-brown for anger or embarrassment, inside the shot; use it at most a few times per film [bằng chứng: visual-042 §1.5; v10/shot-strips/S010.jpg, v10/shot-strips/S049.jpg].
- Proportions: kids and adults ≈ 3.15 heads tall (2.95–3.35), toddlers ≈ 2.1; head size constant; adults have a wider and longer torso; limbs are straight capsules (arm ≈ 0.20, leg ≈ 0.22 head width) with a hard darker band on the screen-right side, no ball joints [bằng chứng: rig-measure.json → figures; corrections.md → #10].
- Identity = hair or hat shell + garment colour; role = costume (suit and tie, jumpsuit, uniform, scrubs, onesie) [bằng chứng: visual-042 §1.6; v06/shot-strips/S018.jpg].
- Sets: about 40 % of character shots are frontal stage flats (one wall parallel to the picture plane, a strip of floor, figures in a row in front); the rest are three-wall box rooms or one-point corridors in real perspective. Rooms carry 3–6 props that say what the place is, flat walls often with a two-tone dado band; clutter only where it is the point (shelves, stacks, stands) [bằng chứng: visual-042 §2.4, §2.5; v01/shot-strips/S150.jpg, v02/shot-strips/S017.jpg].
- Depth layers: 2–3 layers; mid+bg 35 %, mid+bg+far 26 %, fg+mid+bg 23 %, fg+mid+bg+far 13 %; a sharp foreground layer in 35 % of shots and a foreground occluder in 23 %; a blurred foreground only in 8.5 % [bằng chứng: visual-042 §2.6; v*/shots.json → layers, occluder, foreground_blur].
- Measured depth by shot size (depth model over shot frames; layers, spread = depth interquartile range, flat = share of the far plane, ramp = share on depth slopes, fg = share in the nearest layer; p50 values): huge (n=262) layers 2, spread 0.458, flat 0.283, ramp 0.389, fg 0.202; wide (n=1155) layers 2, spread 0.422, flat 0.326, ramp 0.305, fg 0.201; medium (n=876) layers 2, spread 0.414, flat 0.372, ramp 0.195, fg 0.166; close (n=210) layers 2, spread 0.40, flat 0.40, ramp 0.133, fg 0.183; extreme close (n=74) layers 2, spread 0.528, flat 0.518, ramp 0.056, fg 0.262 (2,577 shots with depth over all 12 videos). Wider shots carry more floor and wall slope (ramp 0.39 huge → 0.06 extreme close) and less flat backdrop; a film shot must not be nearer or shallower than this for its size [bằng chứng: save.depth_refs → measured.by_size; v*/shots.json → depth_m; v09/shot-strips/S198.jpg, v04/shot-strips/S003.jpg, v05/shot-strips/S025.jpg].
- Focus: 71 % of the frame in focus (67–75 %), the subject sharp in 99.7 % of shots; huge shots deep (74 %), wide and medium mid depth, extreme close-ups (81 %) and inserts (94 %) shallow [bằng chứng: summary.json → focused_share_p50, subject_sharp_share; visual-042 §4.6].
- Crowds are instanced copies of the rig in 6–8 garment hues, frozen while the leads act; at stadium scale they become a texture of eyes and dots [bằng chứng: visual-042 §1.11; v01/shot-strips/S178.jpg].

## 3. Colour logic

- Neutral ground, colour from accents: per-shot chroma 0.037 (0.030–0.046), the most saturated palette entry 0.051; set palette warm greys and an ink violet (#cec7c3 25 %, #29232c 16 %, #a0a198 14 %, #656571 10 %), blue-greys and one wood brown; no clipped darks or whites. Never raise the overall saturation to match the accents [bằng chứng: summary.json → by_orientation.landscape.palette, dark_p50, bright_p50; visual-042 §3.1].
- Chromatic area has two poles: blue-violet (41 % of chromatic weight, hue 240–300°) against warm wood and beige (35 %, hue 30–90°); green and red are minor [bằng chứng: visual-042 §3.2].
- Yellow is reserved for the hero; pink/magenta for glow graphics and status auras (a palette entry in only 1.8 % of shots); purple for inner-voice rings and sound arcs [bằng chứng: visual-042 §1.7, §1.10, §3.2].
- Key: mid-high and low contrast; per shot p50 0.635 (0.503–0.707), contrast 0.488 [bằng chứng: visual-042 §3.3; v*/shots.json → key].
- Light curve across the film: the key dips from the promise toward the climax and lifts for the ending (shot p50 by part: hook 0.636, promise 0.669, escalation 0.612, turn 0.588, payoff 0.558, ending 0.612) as night and dusk rise from ≈ 6 % of shots in the hook to ≈ 20 % at the climax; hue barely moves. Half the films put the climax at night, in an arena or at dusk, and most end brighter than the climax [bằng chứng: color.json → by_part; visual-042 §3.5, §3.6].
- Night is a blue-violet scene grade, never a dark void: night shots p50 0.40 (0.35–0.48), cooler, slightly more chroma than interiors, windows and lamps stay warm; day exteriors are the brightest [bằng chứng: visual-042 §3.4; v01/shot-strips/S113.jpg].
- Memory flashbacks are a soft haze or bloom over a desaturated close shot; full grayscale with side bars and a year tag is rare (one short history insert) [bằng chứng: visual-042 §3.8; v04/shot-strips/S163.jpg, v08/shot-strips/S157.jpg].
- Colour turns inside a shot mark beats: police-light washes, a lamp switching off, a window passing from day to night across a montage [bằng chứng: visual-042 §3.9].
- Example palette (example only): wall #cec7c3, head #29232c, slate #656571, wood #73513e, hero yellow #f2c230, glow pink #ff4fa3. [xưởng]

## 4. Type & subtitles

- In-world type only: a floating pink neon tag (glowing outline letters) over one figure, held across many shots and resized with shot scale; small dark callout tags with a pink edge and a leader line; a pink ring gauge with a number that can float over the hero for a whole act [bằng chứng: visual-042 §5.4; v01/shot-strips/S020.jpg, v08/shot-strips/S012.jpg].
- Dialogue bubble: white rounded rectangle with a tail, filled word by word with the line; inner voice: scalloped white bubble in capitals with concentric purple rings round the head [bằng chứng: visual-042 §5.5, §1.9; v03/shot-strips/S053.jpg].
- Full-frame cards are 4–5 % of shots, peaking in the middle of the film (≈ 7 %) and fewest in the hook and the climax (≈ 2 %); three backgrounds: navy infographic panel, light off-white panel with vignette, flat icons over the blurred set. A card builds over 4–7 s [bằng chứng: visual-042 §5.1, §5.2; camera-042 §8].
- Time tags: a small dark day-counter top-left held through a sequence, clock inserts for time jumps [bằng chứng: visual-042 §5.6; v02/shot-strips/S082.jpg].
- Subtitles: the studio burns a lower subtitle line in a clean bold sans; bubbles and labels must not overlap it [xưởng].
- Reading time: hold any text ≥ max(1.8 s, speech + 0.6 s) [xưởng].
- Fonts: licence-free bold geometric sans (e.g. Nunito/Fredoka for bubbles, Montserrat for numbers) [xưởng].

## 5. Motion quality

- 30 fps, smooth (not stepped) [bằng chứng: video.json → fps 30].
- Acting is a few strong held poses, not many gestures: hand on head, both arms up, hands on hips, pointing, shrug with open palms, slump or lying flat, hand over mouth; labelled gestures per shot median 2 (0: 10 %, 1: 19 %, 2: 36 %, 3: 25 %) [bằng chứng: visual-042 §1.8; v*/shots.json → gestures].
- The camera moves from frame 1; the character's first motion comes later, 1.25–2.83 s after the cut (p50 2.0 s); eyes and blinks stay alive the whole shot [bằng chứng: camera-042 §6; craft.json → inner.rise_s].
- Big body actions still get a 5–15 % push; there is no locked frame for action [bằng chứng: camera-042 §11 row 6; v09/shot-strips/S118.jpg].
- Travel (walk, ride, drive) is shown by the subject moving in a static or gently pushed frame, into depth or across [bằng chứng: camera-042 §5; v09/shot-strips/S119.jpg].
- Graphic marks carry inner states: purple rings (inner voice), purple arcs from the mouth (shouting), a white ring flash and sparkles (idea, glow-up), radiating lines (crying), floating z marks, music notes [bằng chứng: visual-042 §1.9; v04/shot-strips/S033.jpg].
- Background crowds are frozen; only leads act. Graphics pop in with overshoot and fade out; bubbles fill word by word [bằng chứng: visual-042 §1.11, §5.5].

## 6. Camera grammar

Measured over whole videos (2,911 shots): wide 42.8 %, medium 33.0 %, huge 9.8 %, close 6.6 %, insert 3.0 %, extreme close 2.2 %; eye level 91 %, over-the-shoulder 4 %, high 3 % (huge shots are the ones often high, 22 %); centred 55 %, thirds 36 %; normal lens 85 %, wide lens on corridors, crowds and arenas [bằng chứng: visual-042 §4.1–4.3, §4.7; summary.json → shot_grammar; camera-042 §2].

| Move | What it expresses | Can serve |
|---|---|---|
| Centred eased 2D push, on almost every shot: ≈ 3.2 %/s (2.35–4.68), total ≈ 9 % scaled to length (≈ 6.5 % at 1–2 s, ≈ 17 % at 5–8 s, minimum ≈ 5 %); Easy Ease over the whole shot (15 % of the move done at ¼, 51 % at ½, 87 % at ¾), starting on the first frame and landing on the last | quiet attention, "keep watching" | a rule shown; a reaction; a dialogue line; a big action [bằng chứng: camera-042 §5, §6; camera.json → rate_pct_s, ease] |
| Near-still frame — only 1.7 % of shots, never two in a row | a beat of stillness that stands out | a held stare; a frozen crowd tableau; a silent reveal [bằng chứng: camera-042 §5] |
| Pull-out — 9 % of shots, larger than pushes (19 % p50); 70 % of shots that change scale inside the shot end tighter, 30 % looser | scale, consequence, leaving | a scene exit to a lonely huge view; the crowd grows; the final shot [bằng chứng: camera-042 §4, §5; v02/shot-strips/S013.jpg] |
| Big travel push, 100–350 % over 4–6 s from a huge or wide view down to a medium (≈ 3–5 % of shots) | landing on the subject of a beat | entering a new place; finding the one person; a reveal [bằng chứng: camera-042 §4; v01/shot-strips/S031.jpg] |
| Flat lateral 2D slide > 100 px (12.5 % of clean moves, mostly wide and huge), no parallax (4 shots in 2,911) | breadth, a row of things | across a crowd; along a banner or a stair; a line of lockers [bằng chứng: camera-042 §5; camera.json → drift_px, parallax] |
| Hold then move (10 % of shots, hold ≈ 1.2 s) | a beat that lands late | a push that starts on a spoken line; a snap zoom to a clock or a detail; a fast slide out in the last quarter into the next place [bằng chứng: camera-042 §6; v08/shot-strips/S025.jpg] |
| Fast punch-in > 5 %/s — 22 % of clean moves, 40 % in the hook, 24 % near the end | shock, a number landing | a price, an alarm, a stare [bằng chứng: camera-042 §5] |
| Prop close-up with shallow focus, slow push 20–60 % over 3–4 s, a mitten entering from the bottom edge (the hero's yellow sleeve in POV) | the one object that matters | a phone message, a ticket, a note [bằng chứng: visual-042 §4.10; camera-042 §8; v05/shot-strips/S080.jpg] |

- Cut rhythm: median shot 3.07 s (2.37–3.93), 18–19 cuts/min, very little length variety (13 % of shots under 2 s, 1.3 % over 6 s), no burst montages, no long takes. The hook cuts fastest (median 2.4 s, 12–13 shots in the first 30 s); from about 40 % of the film the rate settles at ≈ 17.5/min; the ending is slowest (median 3.5 s) [bằng chứng: camera-042 §1; v*/shots.json → t0, t1].
- Scale at a cut: same 36 %, one step 45 %, two steps 15 %, three or more 4 %; tighter and looser equally often; a same-scale cut always changes angle (reverse, side, behind). 12 % of shots end at another scale through the zoom (mostly wide→medium, huge→wide); the everyday ≈ 9 % push never changes scale [bằng chứng: camera-042 §3, §4; visual-042 §4.5].
- Consecutive shots both push on 70 % of cuts: contrast comes from scale and angle at the cut, not from move versus no move [bằng chứng: camera-042 §5].
- Place holding is bimodal: dialogue scenes hold 4–8 shots in one place (wide two-shot → reverse or dirty single → medium on the speaker → reaction → back to wide, each cut flipping side or angle); explanation passages hop place every 1–2 shots (one wide, one closer) or cross-cut two places A-B-A-B. The hook stays in one place (84 % of hook cuts) [bằng chứng: camera-042 §7, §9; v10/shot-strips/S102.jpg, v04/shot-strips/S126.jpg].
- Places: many cutaway places around one home set; the home set holds 8–18 % of shots and returns often (52 % of visits revisit a place). About 62 % of first visits open wide or huge; 28 % open closer and widen later [bằng chứng: summary.json → shot_grammar.top_set_share; camera-042 §7].
- Close coverage is small: close + extreme close 10.7 %, inserts 3.2 %; a close shot is one face reacting or one prop, and 28 % of close shots are cutaways between wider shots of the same place [bằng chứng: camera-042 §8].
- The last shot widens or holds: it is the longest at the end (4.5–9 s); half the films end on a strong pull-back (−32 % to −66 %) to the home set or an exterior small in frame, the rest on a gentle push on the hero [bằng chứng: visual-042 §4.9; camera-042 §1; v02/shot-strips/S373.jpg].
- Transitions: hard cuts 99 %; a light flash for a time jump or flashback (≈ 1 per film), a dissolve only into archive inserts or a time-lapse on one set, a whip done inside the outgoing shot then a hard cut [bằng chứng: camera-042 §10; v05/shot-strips/S043.jpg].

## 7. Sound palette

- Narrator: one warm, quick voice in second person present, from frame 0; 156 wpm overall (153–161), slower in the opening (≈ 136) and the closing question (≈ 133) and ≈ 8 % slower in the aftermath (≈ 147); pauses 0.33 s (in sentence), 0.51 s (between sentences), 0.82 s (between paragraphs), 0.71 s before a number [bằng chứng: script-042 → D1, D2, E1, E2; v*/sound.json → speech].
- Character lines: short unattributed quotes woven into the narration (1–5 words), shown as bubbles; small vocal reactions at voice level, 2–4 per minute [bằng chứng: script-042 → D10, table F].
- Music: a light, upbeat bed under ≈ 94 % of the film, on in the whole opening; the only section change is a ≈ 2 dB drop through the long descent [bằng chứng: script-042 → F1, F2; v*/sound.json → music.windows].
- Hushes are planned: 5–10 true silences per film of ≈ 0.9 s (0.7–1.26 s), in the opening (9 of 12 films in the first 50 s), in the descent (≈ 0.9 per minute) and on the climax reveal; almost none in the comic montage [bằng chứng: script-042 → E3, E4; v*/sfx.json → silences].
- SFX: one literal sound per on-screen action, a ding on each reveal or number, a swish on many cuts; density falls across the film: ≈ 15 per minute in the upside montage, 13.6 in the scale-up, 11.2 in the descent, ≈ 9 at the climax and after (12 per minute over the whole film) [bằng chứng: script-042 → F3; v*/sfx.json → events].
- Mix: −14 LUFS integrated, loudness range ≈ 3.3–4.1 LU [bằng chứng: summary.json → lufs, lra].

## 8. Native moves

- **Neon tag.** A glowing pink word floats above one figure and follows it across shots, resized with shot scale. *Fits content like:* who holds the secret; the one person who can see the power; the target of a rumour [bằng chứng: visual-042 §5.4].
- **Status aura.** A pink rim glow on one hero for a whole film, or on many crowd heads to show who has a property. *Fits content like:* the winner of a draw; everyone carrying a hidden trait; the members of a club [bằng chứng: visual-042 §1.10; v06/shot-strips/S034.jpg].
- **Head colour turn.** The head drains grey or flushes red inside the shot. *Fits content like:* a bill arriving; being caught; a public embarrassment [bằng chứng: visual-042 §1.5].
- **One-colour crowd, odd hero.** Everyone in one colour, the hero in yellow. *Fits content like:* inmates, fans, uniformed staff, a choir [bằng chứng: visual-042 §1.7, §1.11].
- **Gauge or value pop.** A pink ring gauge or a number beside the hero, held for an act. *Fits content like:* luck level, money earned, followers, days left [bằng chứng: visual-042 §5.4; v08/shot-strips/S129.jpg].
- **POV hand insert.** The yellow sleeve and mitten enter from the bottom edge to hold or point. *Fits content like:* a bank alert, a test score, a letter, a viral post [bằng chứng: visual-042 §4.10].
- **Clock insert.** A wall or digital clock in its own shot, sometimes reached by a snap zoom out of a wide shot, to jump time [bằng chứng: camera-042 §8; v06/shot-strips/S044.jpg].
- **Fact card.** A navy or light infographic panel (map with dots, line chart, icon row with a big number, counter running up) built over 4–7 s for one real-world fact, then straight back [bằng chứng: visual-042 §5.2; camera-042 §8; v08/shot-strips/S136.jpg].
- **Final pull-back.** The last shot pulls far back from the hero to the home set or a street, small in frame. *Fits content like:* life goes on; the secret kept; the town asleep [bằng chứng: visual-042 §4.9].

## 9. Pitfalls of the medium

- A locked camera reads as a mistake in this style: give every shot an eased push, even big actions [bằng chứng: camera-042 §11 row 6].
- A linear push with short ease ends reads as a different film: ease over the whole shot (0.15 / 0.51 / 0.87) [bằng chứng: camera-042 §6].
- Parallax or a 3D camera through the room reads as another style: keep zooms and slides flat 2D [bằng chứng: camera-042 §5].
- Too many medium shots crowd the frame: wide is the workhorse [bằng chứng: visual-042 §4.1].
- "Still camera" numbers lie for zooms: measure pushes per shot, not frame slide [bằng chứng: camera-042 §0].
- Faces centred on a turned head look pasted: offset the face toward the facing direction [bằng chứng: visual-042 §1.4].
- Ball hands without a thumb read as another rig: draw mittens with a thumb [bằng chứng: visual-042 §1.2].
- Too dark a grade kills the look: keep night near shot p50 0.40 and the film's light curve gentle [bằng chứng: visual-042 §3.4, §3.5].
- Hero lost in a crowd: never give a side character yellow; add an aura when the crowd is dense [bằng chứng: visual-042 §1.7, §1.10].

## 10. Engine

The studio builds this style as an After Effects film (`film.json → engine "ae"`): the shared sphere-head rigs in `tools/ae/kit/` (`CU.who`, `CU.place`, `CU.mate`, `CU.carry`; rig `ball@3` with `age` kid | adult | toddler, built to the measured proportions of this style), Blender rooms from `tools/blender/kit/` (`k.set`, `k.cam`, `k.cast`, `k.crowd`, `k.light`) as still plates behind them (frontal flats and box rooms), the measured 2D eased push from the Camera review, and graphics (labels, bubbles, pops, cards) as AE layers. A minimal start: one Blender `livingroom` or `kitchen` plate, a hero in yellow and two classmates from `CU.mate`, a 3.2 %/s push eased over the whole shot, a pink neon tag over one classmate. For a code-only page (`render(t)`), see the proof page in this style's evidence and the base style's engine (based on memphis-diorama: three.js with a normal-and-depth outline pass and flat materials; take its outline pass and flat shading, none of its colour or pattern rules). In AE, outlines come from the rig strokes and a Blender line-art pass on the rooms. [xưởng]

## 11. Film structure

The channel follows the reference structure: see [STRUCTURE.md](STRUCTURE.md) (sections, anchors, time shares, narration rhythm, ending). Stories, lines, characters and names are always our own [bằng chứng: channels/dusk-hypothetical → decisions 2026-11-13; script-042 → table C].
