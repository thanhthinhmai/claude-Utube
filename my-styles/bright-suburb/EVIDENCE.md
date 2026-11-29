# Evidence

Set (2026-11-29, current): 12 landscape videos (1280×720, 30 fps), measured end to end: 9,400 s, 2,911 shots, whole transcripts (1,749–3,074 words each), sound and effects for all 12 videos. Shot labels come from two independent passes; 2,662 of 2,911 shots (91 %) agree and the 249 disagreed shots are left out of scale and framing numbers. Three whole-video reports: `analysis/visual-042.md`, `analysis/camera-042.md`, `analysis/script-042.md`.

Set (2026-11-28, first draft): 12 landscape videos (1280×720, 30 fps, 10.7–20 min each), five 30–60 s windows measured per video (2160 s in all), plus a transcript of the last 20 % of each video for the ending. Three independent analysis reports (visual, motion-depth, sound-script) and a cross-check against the numbers and sheets.

## Key numbers, whole videos (2026-11-29)

| Metric | Median | Range | Source |
|---|---|---|---|
| luma p50 | 0.52 | 0.47–0.56 | summary.json |
| per-shot chroma | 0.037 | 0.030–0.046 | v*/shots.json → key.chroma |
| per-shot key p50 / contrast | 0.635 / 0.488 | 0.503–0.707 | v*/shots.json → key |
| median shot length | 3.07 s | 2.93–3.20 s per video | v*/shots.json → t0, t1 |
| cuts per minute | 18.5 | 18.1–19.1 | v*/shots.json |
| scale wide / medium / huge / close / insert / extreme close | 42.8 / 33.0 / 9.8 / 6.6 / 3.0 / 2.2 % | wide 38.5–45.8 % | v*/shots.json → scale |
| angle eye / ots / high / top / low | 91 / 4.2 / 3.6 / 1.2 / 0.5 % | eye 86–96 % | summary.json → shot_grammar |
| scale change at cut | 65.8 % | 57–72 % | summary.json → shot_grammar |
| camera: visible zoom / push / pull / near-still | 92.7 / 83.6 / 9.1 / 1.7 % | — | v*/camera.json |
| push rate (full-eased moves) | 3.22 %/s | 2.35–4.68 | v*/camera.json → rate_pct_s |
| ease at ¼ / ½ / ¾ of the shot | 0.15 / 0.51 / 0.87 | 0.13–0.16 / 0.49–0.54 / 0.85–0.89 | v*/camera.json → ease |
| parallax | 4 of 2,911 shots | — | v*/camera.json → parallax |
| hard cuts | 99.0 % | — | v*/camera.json → transition |
| frame in focus | 71 % | 67–75 % | summary.json |
| foreground layer / occluder / blurred foreground | 34.8 / 23.3 / 8.5 % | — | v*/shots.json → layers, occluder, foreground_blur |
| labelled places per film / top set share | 64.5 / 12.7 % | 36–79 / 7.7–39 % | summary.json → shot_grammar |
| words per minute | 156 | 153–161 | v*/words.json |
| hushes per film | 8 | 5–10 | v*/sfx.json → silences |
| confident effects per minute | 12.0 | 11.3–13.1 | v*/sfx.json |
| music on | 94 % | 93–96 % | v*/sound.json → music.windows |
| loudness | −14 LUFS | −14 | summary.json |

## Whole-video report summaries (2026-11-29)

- **Visual (visual-042).** The one-rig cast is confirmed, with mitten hands that have a thumb and a head that changes colour for shock or anger. Wide, not medium, is the main scale. About 40 % of character shots are frontal stage flats. A sharp foreground layer appears in a third of shots. The colour base is near-neutral (chroma 0.037) with a blue-violet against wood/beige split. The key follows a light curve that dips toward the climax and lifts for the ending. Flashbacks are mostly haze. Full-frame cards are 4–5 % of shots on three backgrounds. A pink aura marks status. Half the films end on a strong pull-back.
- **Camera (camera-042).** Almost every shot moves. The move is a centred 2D push of ≈ 3.2 %/s with Easy Ease over the whole shot, total scaled to length. Near-still shots are 1.7 %, pulls 9 % (larger), there is no parallax, and flat lateral slides cover 12.5 % of clean moves. Cuts come every 3.07 s, 18–19 per minute, with little variety; the hook is fastest and the rate settles after 40 %. At a cut the scale stays 36 %, moves one step 45 % and two steps 15 %, and same-scale cuts change angle. Place holding is bimodal: dialogue holds 4–8 shots, explanation hops every 1–2 shots, and the hook stays in one place. The camera summary's old cut numbers (5.76 per minute) are a different measure and are not used.
- **Script (script-042).** Nine anchored sections: hook to a premise at ≈ 32 s, a fixed pivot and a fixed scale signpost, upside, scale, a turn at ≈ 40 %, a long descent with attempts and a low point, a decision at ≈ 82 %, aftermath and coda with an inverted replay of the opening, and a closing question ≈ 4.85 s before the end. Speed is 156 wpm, slower in the hook, aftermath and closer. Hushes are planned. Effects thin from ≈ 15 to ≈ 9 per minute across the film, and the bed drops ≈ 2 dB in the descent.

## Key numbers (2026-11-28, 3-minute samples; superseded where the whole-video table differs)

| Metric | Median | Range | Source |
|---|---|---|---|
| luma p50 | 0.528 | 0.443–0.575 | summary.json |
| contrast p50 | 0.192 | 0.166–0.229 | summary.json |
| saturation p50 | 0.206 | 0.137–0.261 | summary.json |
| shots per minute (shots.json) | ≈ 19–21 | 18–22.3 | v*/shots.json |
| median shot length | 2.77 s | — | v*/craft.json (n=753) |
| camera push / still / follow / pull / drift | 61.8 / 18.9 / 13.8 / 4.0 / 1.6 % | — | v*/craft.json |
| push speed | 1.67 %/s | 9 % > 5 %/s | v*/craft.json |
| scale medium / wide / huge / close / extreme close | 44.5 / 31 / 11.6 / 5.3 / 3.6 % | — | summary.json → shot grammar |
| angle eye / high / ots / low / top | 82.3 / 6.7 / 5.7 / 1.7 / 0.8 % | — | summary.json |
| scale change between shots | 64.6 % | 52–77 % | summary.json |
| longest same-scale run | 5 | 3–9 | summary.json |
| frame in focus | 79 % | 58–83 % | summary.json |
| subject sharp | 100 % | 96.5–100 % | summary.json |
| foreground blur | 8 % | 2–29 % | summary.json |
| sets per film | 14.5 | 10–20 | summary.json |
| home-set share | 25.8 % | 13–48 % | summary.json |
| loudness | −13.8 LUFS | −14.1 to −13.5 | summary.json |
| loudness range | 3.55 LU | 2.9–4.3 | summary.json |
| speech rate (speaking) | 3.57 words/s | 3.04–3.64 | summary.json |
| first voice | 0.0 s | 0.0 | summary.json |
| music under voice | 94 % of windows | 72–100 % | v*/sound.json |
| confident SFX | 12–13 /min | v01–v04 | v*/sfx.json |
| closer question start | 4.9 s before end | 4.3–6.2 s (8 videos) | v*/words-end.json |

## Report summaries

- **Visual.** One universal sphere-head rig, yellow hero, colour-coded cast, instanced crowds; 19 set types, one home set per film; toon-shaded 3D with thin outlines (corrected, #9), glossy heads, warm off-white ground, blue-violet near-ink; graphics in the room (neon labels, bubbles, pops, phone and paper inserts, infographic panels).
- **Motion-depth.** Most shots are slow eased centred pushes; hard cuts ~every 3 s; one action per shot with constant eye life; frozen crowds; mostly deep focus with prop close-ups shallow.
- **Sound-script.** Voice from frame 0, fast steady second-person narration, steady music bed, literal spot effects; seven-part structure with a fixed beat grid (see STRUCTURE.md).

## Corrections log

| # | Before | After | Evidence | Found by |
|---|---|---|---|---|
| 1 | Camera is mostly still (`still_ratio` 0.796, `motion720_p50` 0.15) | Camera is still in only 18.9 % of shots; 61.8 % are slow centred pushes (median 1.67 %/s zoom). Frame-slide metrics miss centred zooms | v*/craft.json → shots[].cam.type (n=753) | numbers |
| 2 | Cut rate 5.2/min, median shot 5.6 s | ≈ 19–21 cuts/min, median shot 2.77 s; video.json cuts miss same-set cuts | v*/shots.json, v*/craft.json | numbers |
| 3 | shots.json covers the whole video | It covers the five measured windows only (753/753 shots inside `segments`) | t0 vs segments | numbers |
| 4 | ~80 % of shots are indoors | Indoor share depends on the premise (≈ 90 %+ in single-building films, ≈ 60 % in road-heavy films); the home set decides | v*/shots.json → place; v11_shots_1#S033–S047 | both |
| 5 | 16 cross-dissolves | 16 of 18 are window-join artifacts; hard cuts only, dissolves only into archive inserts | video.json → soft_transitions vs segments | numbers |
| 6 | Hero = bald dark head + yellow hoodie | The constant is yellow (hoodie or yellow-toned uniform); hair varies | v06_shots_1#S003, v07 | sheets |
| 7 | Ending is probably a callback (low) | Measured on last-20 % transcripts: quiet coda, time jumps, home scene, motif returns, premise question as the last sentence ≈ 4.9 s before the end | v*/words-end.json | numbers |
| 8 | Set changes faster than shots | The labeller splits one room into sub-sets; one set is held for 2–6 shots at changing scales | v*/shots.json → place runs | both |
| 9 | Soft 3D, no outlines (visual §2) | Thin even dark outlines on every figure, prop and set edge; flat fills with one soft gradient; toon-shaded 3D rooms | proof/out/ref.jpg (v09 53.2 s, full size), v01 150 s, v06 20 s, v11 420 s full-size frames; sheets are too small to show the line | sheets |

## Why based_on = memphis-diorama

The reference is toon-shaded 3D: perspective rooms with a thin outline on every edge and flat fills. Of the library styles, memphis-diorama has the closest technique: three.js with a normal-and-depth outline pass and a flat material. Only that technique is taken; its colour, pattern, frame and diorama rules are not. brick-toy (glossy plastic, no line) was first chosen and dropped after the cross-check found the outlines (#9); scifi-toon (flat vector, boiling line) was rejected because these rooms are true 3D. In the studio the film itself is built with the After Effects sphere-head rigs and Blender rooms with a line-art pass (§10).

- 2026-11-28 correction #10: proportions re-measured in pixels (analysis/rig-measure.md); adults 3.16 heads, not 4.5; capsule limbs; head without outline. STYLE §1 and §10 updated (rig ball@3).
- 2026-11-29 correction #11: measuring went from five 30–60 s windows per video (2160 s, 753 shots) to whole videos (9,400 s, 2,911 shots; two-pass labels, 91 % agreement, 249 disagreed shots left out). Every rule below was re-measured; STYLE, STRUCTURE, TEMPLATE and template.json rewritten (visual-042, camera-042, script-042).
- 2026-11-29 correction #12: scale shares medium 44.5 / wide 31 % → wide 42.8 / medium 33.0 / huge 9.8 / close 6.6 / insert 3.0 / extreme close 2.2 %; eye level 82 → 91 %. STYLE §6, TEMPLATE §3 (visual-042 §4.1, camera-042 §2).
- 2026-11-29 correction #13: camera push 62 % of shots at 1.67 %/s with 0.2–0.3 s ease ends → a push on almost every shot (visible zoom 92.7 %) at 3.2 %/s (2.35–4.68), total scaled to length, Easy Ease over the whole shot (0.15 / 0.51 / 0.87). The old numbers came from frame slide (craft.json), which undercounts zooms. STYLE §1, §6, §9; TEMPLATE §12; template.json → motion.cam_by_scale, push_rate_pct_s, ease_quarters (camera-042 §5, §6).
- 2026-11-29 correction #14: locked frame 19 % for big actions → near-still 1.7 %, never two in a row; big actions still get a 5–15 % push. STYLE §5, §6, §9 (camera-042 §5, §11).
- 2026-11-29 correction #15: follow with parallax 14 % → parallax in 4 of 2,911 shots; flat lateral 2D slides > 100 px on 12.5 % of clean moves; travel shown by subject motion in a static or pushed frame. STYLE §1, §5, §6 (camera-042 §5).
- 2026-11-29 correction #16: pull-back 4 % → 9.1 %, larger than pushes (19 % p50), at scene exits; the last shot is the longest and half the films end on a strong pull-back (−32 % to −66 %). STYLE §6, §8; TEMPLATE §9 (visual-042 §4.9, camera-042 §1, §4).
- 2026-11-29 correction #17: fast punch-in 9 % of pushes → 22 % of clean moves, 40 % in the hook, 24 % near the end. STYLE §6 (camera-042 §5).
- 2026-11-29 correction #18: median shot 2.77 s → 3.07 s, 18–19 cuts/min with little variety; hook fastest (12–13 shots in the first 30 s), ≈ 17.5/min from 40 % on, ending slowest. STYLE §6, STRUCTURE (camera-042 §1).
- 2026-11-29 correction #19: scale change 65 %, longest same-scale run 5 → same 36 / one step 45 / two steps 15 / three or more 4 %, tighter and looser equally often, runs up to 10, a same-scale cut always changes angle; 12 % of shots change scale inside the shot. STYLE §6 (camera-042 §3, §4).
- 2026-11-29 correction #20: one set held 2–6 shots, home set ≈ 26 %, 14.5 sets per film → place holding is bimodal (dialogue 4–8 shots, explanation 1–2 shots or cross-cut), the hook stays in one place, the home set holds 8–18 % (top set median 12.7 %), 64.5 labelled places per film; ≈ 62 % of first visits open wide or huge, not all. STYLE §6, TEMPLATE §6, §10 (camera-042 §7, §9; summary.json → shot_grammar).
- 2026-11-29 correction #21: rooms in full 3D perspective → about 40 % of character shots are frontal stage flats, the rest box rooms or one-point corridors. STYLE §1, §2; TEMPLATE §6 (visual-042 §2.4, medium confidence).
- 2026-11-29 correction #22: ball hands → mitten hands with a separate thumb. STYLE §1, §9; TEMPLATE §2 (visual-042 §1.2).
- 2026-11-29 correction #23: new rule, the head drains grey or flushes red inside the shot to act an emotion (medium confidence, seen in 2 films). STYLE §2, §8; TEMPLATE §1 (visual-042 §1.5).
- 2026-11-29 correction #24: frame in focus 79 % → 71 %; a sharp foreground layer in 35 % of shots and an occluder in 23 % added (blurred foreground stays ≈ 8.5 %); measured depth per shot size from the depth model added to STYLE §2 (visual-042 §2.6, §4.6; save.depth_refs → measured.by_size).
- 2026-11-29 correction #25: colour: luma 0.528 → 0.52; a near-neutral base (chroma 0.037) with a blue-violet against wood/beige split; pink and yellow are tiny areas; a light curve across the film (key dips toward the climax as night and dusk rise, lifts for the ending); night quantified at p50 0.40. STYLE §3, TEMPLATE §5; template.json → light.key_p50_by_part (visual-042 §3.1–3.6; color.json → by_part).
- 2026-11-29 correction #26: flashbacks grayscale or sepia → memory flashbacks are a soft haze; grayscale only in one short history insert. STYLE §3 (visual-042 §3.8).
- 2026-11-29 correction #27: graphics: full-frame cards 4–5 % of shots, peaking mid-film, on three backgrounds; pink aura as status; POV hand insert with the hero's sleeve. STYLE §4, §6, §8; TEMPLATE §8 (visual-042 §1.10, §4.10, §5.1–5.4).
- 2026-11-29 correction #28: transitions: a light flash for a time jump (≈ 1 per film) and a whip done inside the outgoing shot added; cut share 0.976 → 0.99; fade max per film 0 → 1. STYLE §6, TEMPLATE §13 (camera-042 §10).
- 2026-11-29 correction #29: acting: first motion 0.75 s → 2.0 s after the cut (1.25–2.83) while the camera moves from frame 1; median 2 gestures per shot, held strong poses. STYLE §5, TEMPLATE §11 (camera-042 §6, visual-042 §1.8).
- 2026-11-29 correction #30: structure: seven acts with breaks at 25 / 43 / 61 / 80 / 92 % → nine anchored sections: premise ≈ 32 s, pivot ≈ 36 s, scale signpost ≈ 22 %, one sharp turn ≈ 40.5 %, one long descent (the longest block) to the decision ≈ 82 %, aftermath plus coda ≈ 14 %; 61 % is a low point inside the descent, not a break. STRUCTURE (script-042 A1–A7, H1–H3).
- 2026-11-29 correction #31: hook: power shown 2–4 times → 1–3 times, 9–15 sentences, show first then name, slower read. STRUCTURE (script-042 B2–B4, H4).
- 2026-11-29 correction #32: narration speed flat at 144 wpm → 156 wpm (153–161) with a curve: hook ≈ 136, middle 158–160, aftermath ≈ 147, closer ≈ 133; median sentence 6 → 7 words. STYLE §7, STRUCTURE, TEMPLATE §15; template.json → voice.wpm and beats.*.wpm (script-042 D1–D3, H5–H8).
- 2026-11-29 correction #33: fact asides 1–2 → 1–4 per film (p50 ≈ 3), each followed by a line back to "you"; numbers peak in the scale section and fall in the descent instead of rising through the film. STRUCTURE (script-042 D9, C2, C5, H9, H10).
- 2026-11-29 correction #34: "no gaps of silence" → hushes are planned: 5–10 per film of ≈ 0.9 s in the hook, the descent and the climax reveal. STYLE §7, TEMPLATE §14; template.json → sound.hushes_per_film, hush_s (script-042 E3, E4, H12).
- 2026-11-29 correction #35: effects flat 12.5 per minute (4 films) → measured in 12 films and falling: hook 13.0, upside 15.4, scale 13.6, descent 11.2, climax 8.7, aftermath 9.0; the bed drops ≈ 2 dB in the descent; music share 0.962 → 0.94. STYLE §7, TEMPLATE §14 and beat recipe (script-042 F1–F3, H13, H14).
- 2026-11-29 correction #36: beat logic added: climax venue planted in the scale section, 1–4 attempts in the descent, a 2–5 sentence dilemma, a public decision (decline, give away or tell the truth), a coda that replays an opening action with the outcome reversed; closer confirmed in 12 of 12 (8–13 words, ≈ 133 wpm). STRUCTURE (script-042 A9, C5–C9, H15–H18).
- 2026-11-29 correction #37: TEMPLATE beat keys stay the studio's nine but are mapped to the measured sections (explain = premise + pivot, benefit = upside, cost = turn + descent, crisis = climax, ending = aftermath + coda); beat shot lengths, moving share, inserts and scale chains re-measured on whole videos. template.json → motion.still_ratio is kept as is because qc measures films with the same frame-slide instrument; the camtrack value is motion.near_still_share (script-042 H20; camera-042 §0).
