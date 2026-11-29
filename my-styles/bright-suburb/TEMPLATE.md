# Template: Bright Suburb Hypothetical

Bộ tham chiếu: whatif-long · 12 video · học ngày 2026-11-29 · luật hình theo 12 phim 3D, nhịp và âm thanh theo 12 phim (đo cả video: 9,400 s, 2,911 cảnh)

Written in the studio's own words from measurements over whole videos; no story, line, topic or name of the reference set.

## 1. Khuôn mặt và biểu cảm

Faces are flat 2D marks on a glossy, very dark ink-violet sphere: two big white eyes with small dark pupils, thin light brows, a small line mouth that opens into a D shape with a red inside, teeth in a big grin, pink blush, blue tears, round white glasses for elders. Expression comes from lids, brows, pupils, mouth and, a few times per film, the head colour (drained grey for shock, flushed red-brown for anger). The face slides toward where the figure looks; from behind the head is a blank ball. Eyes stay alive through every shot.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| eye width / head width | 0.25–0.3 | 0.25–0.3 | visual §3.3 (11 frames) |
| head ÷ height (kid) | 0.30 | 0.27–0.31 | rig-measure.json |
| close-up subject centred | 0.964 | 0.964 | template.json → framing.by_scale.cu.middle |

Bằng chứng: v05_shots_2.jpg#S070, v05_shots_1.jpg#S040, v12_shots_2.jpg#S053, v09_shots_4.jpg#S174, v10_shots_1.jpg#S010, v10_shots_2.jpg#S049
Nên làm: offset the face toward the look direction; animate lids and pupils on every shot; use a head colour turn for shock or anger
Không nên làm: stretch or squash the head; draw a nose, ears or a neck
Trong bộ dựng: rig `ball@3` face controls via `CU.who`, `CU.mate`

## 2. Thân và trang phục

One rig for all: a matte tube body, thin straight capsule limbs, mitten hands with a separate thumb, white sneakers. Kids and adults ≈ 3.15 heads tall (2.95–3.35), toddlers ≈ 2.1; head size stays the same, adults have a wider, longer torso. Identity is a hair or hat shell plus garment colour; role is the costume. The hero always wears yellow and is the only yellow figure in a scene.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| head ÷ height (adult) | 0.22 | 0.22–0.23 | rig-measure.json |
| shots with a strong yellow palette entry | 0.093 | 0.093 | visual-042 §1.7 |

Bằng chứng: v01_shots_3.jpg#S110, v07_shots_2.jpg#S052, v11_shots_1.jpg#S034, v12_shots_5.jpg#S218, v06_shots_1.jpg#S018, v03_shots_4.jpg#S189
Nên làm: change hair, hat and colour to make a new character; keep yellow for the hero; draw a thumb on every hand
Không nên làm: give anyone but the hero yellow; draw ball hands or full fingers
Trong bộ dựng: `CU.who` (hero), `CU.mate` (cast), rig `ball@3`, `CU.carry` for props in mitten hands

## 3. Bố cục theo cỡ cảnh

Wide is the workhorse (43 %), then medium (33 %), huge (10 %), close (7 %), insert (3 %), extreme close (2 %). Medium and wide shots keep the subject in the middle columns (centred 55 %, thirds 36 %); huge, close and insert shots are centred. Eye height is the default (91 %).

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| wide share | 0.428 | 0.385–0.458 | template.json → framing.scale_share.wide |
| medium share | 0.33 | 0.291–0.358 | template.json → framing.scale_share.med |
| scale change at cut | 0.658 | 0.573–0.724 | template.json → framing.scale_change_share |
| medium off-centre | 0.161 | 0.161 | template.json → framing.by_scale.med.off_centre |

Bằng chứng: v10_shots_3.jpg#S102, v09_shots_3.jpg#S118, v01_shots_4.jpg#S150, v02_shots_1.jpg#S017
Nên làm: make wide the default and alternate wide and medium by angle; change scale on about two cuts in three
Không nên làm: build a film mostly of medium shots; push the subject to a frame edge
Trong bộ dựng: `CU.place`, camera option from the Camera review

## 4. Độ sâu theo cỡ cảnh

Huge shots are deep, wide and medium shots mid depth, extreme close-ups and inserts shallow; 71 % of the frame in focus, the subject always sharp. Depth comes from 2–3 layers: a sharp foreground layer in 35 % of shots and an occluder in 23 %, but a blurred foreground only in 8.5 %.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| frame in focus | 0.71 | 0.67–0.75 | summary.json → by_orientation.landscape.shot_grammar.focused_share_p50 |
| medium in focus | 0.667–0.917 | 0.667–0.917 | template.json → framing.by_scale.med.focused_share |
| medium foreground blur | 0.137 | 0.137 | template.json → framing.by_scale.med.foreground_blur |
| foreground layer share | 0.348 | 0.321–0.367 | visual-042 §2.6 |

Bằng chứng: v05_shots_3.jpg#S116, v10_shots_3.jpg#S103, v01_shots_3.jpg#S110, v12_shots_3.jpg#S120
Nên làm: put a sharp foreground layer (desk edge, seat backs, shoulder) in about one shot in three
Không nên làm: blur the subject; shoot wide sets shallow
Trong bộ dựng: Blender `k.cam(dof=…)`, AE camera blur on foreground layers

## 5. Ánh sáng

Soft even key, warm window patches and lamp pools, contact shadows, a soft vignette. Mid-high key, low contrast; the key dips toward the climax as night and dusk scenes rise, then lifts for the ending. Night is a blue-violet grade that stays readable with warm windows.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| key p50, promise | 0.669 | 0.669 | template.json → light.key_p50_by_part.promise |
| key p50, payoff | 0.558 | 0.558 | template.json → light.key_p50_by_part.payoff |
| key p50, ending | 0.612 | 0.612 | template.json → light.key_p50_by_part.ending |
| luma p50 | 0.52 | 0.47–0.56 | summary.json |

Bằng chứng: v03_shots_1.jpg#S001, v05_shots_4.jpg#S169, v01_shots_3.jpg#S113, v09_shots_4.jpg#S184
Nên làm: plan the light curve across the film; keep night shots near p50 0.40 with warm windows
Không nên làm: grade the whole film dark; clip darks or whites
Trong bộ dựng: Blender `k.light`, AE look layer in `look.jsx`

## 6. Bối cảnh và đạo cụ kể chuyện

Many places around one home set: an everyday suburb (kitchen, school hallway, living room, bedroom, classroom, offices, shops, streets) plus cutaway places (studio desk, stage, space, a distant past, an arena, a courtroom). About 40 % of character shots are frontal stage flats with a floor strip and figures in a row; the rest are box rooms and one-point corridors. Rooms carry 3–6 telling props.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| labelled places per film | 64.5 | 36–79 | summary.json → by_orientation.landscape.shot_grammar.sets |
| home-set share | 0.127 | 0.077–0.391 | summary.json → by_orientation.landscape.shot_grammar.top_set_share |

Bằng chứng: v01_shots_4.jpg#S150, v02_shots_1.jpg#S017, v07_shots_2.jpg#S075, v09_shots_2.jpg#S072, v04_shots_3.jpg#S126
Nên làm: pick one home set from the premise and many short cutaway places; hold dialogue scenes 4–8 shots in one place, hop places every 1–2 shots in explanation passages
Không nên làm: invent grime or clutter; build every set as a deep perspective room
Trong bộ dựng: Blender `k.set` rooms (classroom, kitchen, livingroom…), `custom:` sets from kit parts

## 7. Đám đông

Crowds are instanced copies of the rig in 6–8 garment hues; at stadium scale a texture of eyes and dots. Crowds hold still; leads act. A pink aura can mark one figure or many crowd heads.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| crowd colours | 6–8 | 6–8 | visual-042 §1.11 |
| crowd framing share | 0.116 | 0.097–0.194 | visual-042 §1.11 |

Bằng chứng: v01_shots_4.jpg#S178, v07_shots_5.jpg#S196, v06_shots_1.jpg#S034, v06_shots_4.jpg#S185
Nên làm: freeze the crowd and give the leads one action; add a pink aura to the focus figure
Không nên làm: animate every crowd figure; put a yellow figure in the crowd
Trong bộ dựng: Blender `k.crowd`, AE glow on the focus layer

## 8. Thẻ số liệu

Numbers live in the room (a pink value pop, a ring gauge held over an act, callout tags) or on a full-frame card: a navy infographic panel, a light vignette panel, or icons over the blurred set, built over 4–7 s. Cards are 4–5 % of shots, most in the scale-up and descent.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| insert share in scale beat | 0.057 | 0.057 | template.json → beats.scale.insert_share |
| full-frame card share | 0.04 | 0.035–0.067 | visual-042 §5.1 |
| numbers per minute | 5.8 | 5.3–8.3 | script-042 D6 |

Bằng chứng: v02_shots_6.jpg#S276, v03_shots_2.jpg#S073, v06_shots_3.jpg#S105, v12_shots_3.jpg#S138, v08_shots_3.jpg#S136
Nên làm: pop the number next to the thing it counts, hold ≥ 1.8 s; build fact cards over 4–7 s
Không nên làm: put a card in the hook or at the climax decision
Trong bộ dựng: AE text layer with overshoot pop (`look.jsx`)

## 9. Thẻ tiêu đề và thẻ câu hỏi cuối

No title card and no text end card: the voice starts at frame 0, and the film closes with one yes/no question that restates the premise, 8–13 words, read slowly over the last shot about 5 s before the end. Half the films make that last shot a strong pull-back to the home set or a street.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| closer starts before end | 4.85 s | 4.63–5.12 s | script-042 C9 (12 films) |
| last shot length | 4.858–5.475 s | 4.858–5.475 s | template.json → beats.sting.shot_s |

Bằng chứng: v02_shots_8.jpg#S373, v03_shots_5.jpg#S239, v05_shots_5.jpg#S228, v01_shots_5.jpg#S215
Nên làm: end on a pull-back or a slow push on the hero while the closer question plays
Không nên làm: add a title card or a text end card
Trong bộ dựng: AE last shot `CU.end`

## 10. Cảnh không khí

Huge shots open places (68 % follow a place change), often high (22 %); they push most and pull most. About 62 % of first visits open wide or huge; the rest open closer and widen later.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| huge shots moving | 0.954 | 0.954 | template.json → motion.cam_by_scale.huge.moving |
| huge share | 0.098 | 0.062–0.114 | template.json → framing.scale_share.huge |

Bằng chứng: v01_shots_1.jpg#S031, v04_shots_2.jpg#S089, v06_shots_3.jpg#S121, v07_shots_3.jpg#S125
Nên làm: open most new places wide or huge with a push or a travel push down to the subject
Không nên làm: hold an empty establishing shot longer than 4 s
Trong bộ dựng: Blender plate + AE 2D push

## 11. Diễn xuất nhân vật

A few strong held poses (hand on head, arms up, hands on hips, pointing, shrug, slump, hand over mouth), median 2 gestures per shot; the camera moves from frame 1 and the character's first motion comes about 2 s after the cut; eyes and blinks never stop.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| first motion after cut (s) | 2.0 | 1.25–2.83 | template.json → motion.rise_s |
| active share, still-camera person shots | 0.531–1.0 | 0.531–1.0 | template.json → motion.person_still_cam_active |

Bằng chứng: v08_shots_2.jpg#S063, v02_shots_4.jpg#S179, v05_shots_2.jpg#S070, v07_shots_3.jpg#S134
Nên làm: one strong pose per shot, reached after the push has begun, then hold
Không nên làm: leave a lead frozen for 2 s or more; stack many small gestures
Trong bộ dựng: `CU.who` poses, `CU.arc`, `CU.inHand`

## 12. Chuyển động máy

Every shot moves: a centred 2D push of about 3.2 %/s eased over the whole shot (15 % of the move at ¼, 51 % at ½, 87 % at ¾), total scaled to shot length; pull-outs on 9 % (bigger, at scene exits and the last shot); near-still only 1.7 %; flat lateral slides, no parallax; a hold-then-move on 10 %.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| push rate %/s | 3.22 | 2.35–4.68 | template.json → motion.push_rate_pct_s |
| medium push share | 0.853 | 0.853 | template.json → motion.cam_by_scale.med.push |
| medium zoom %/s | 2.306–4.244 | 2.306–4.244 | template.json → motion.cam_by_scale.med.zoom_pct_s |
| pull share | 0.091 | 0.091 | template.json → motion.pull_share |
| near-still share | 0.017 | 0.017 | template.json → motion.near_still_share |

Bằng chứng: v01_shots_1.jpg#S031, v02_shots_1.jpg#S013, v08_shots_1.jpg#S025, v03_shots_4.jpg#S185, v05_shots_1.jpg#S005
Nên làm: use the Camera review option with a 3.2 %/s push eased over the whole shot; pull out at scene exits
Không nên làm: lock the frame for action; use short ease ends on a linear move; add parallax
Trong bộ dựng: `camera suggest|choose`, planCam in `CU.end`

## 13. Chuyển cảnh

Hard cuts on 99 % of shots; a light flash for a time jump or flashback, a dissolve only into archive inserts or a time-lapse on one set, a fade only on a night set; a whip is a fast slide inside the outgoing shot, then a cut.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| cut share | 0.99 | 0.99 | template.json → transitions.cut |
| fades per film (max) | 1 | 0–1 | template.json → transitions.fade_max_per_film |
| flashes per film | 1.33 | 1.33 | template.json → transitions.streak_per_film |

Bằng chứng: v05_shots_1.jpg#S043, v10_shots_4.jpg#S158, v03_shots_3.jpg#S127
Nên làm: cut on the action; flash only on a time jump
Không nên làm: cross-fade between story scenes
Trong bộ dựng: AE comp order in `ae build`

## 14. Âm thanh

A light upbeat bed under nearly the whole film, ≈ 2 dB lower through the descent; one literal spot effect per on-screen action, a ding on reveals, swishes on cuts; effects densest in the upside montage and thinning as stakes rise. Hushes are planned: 5–10 of ≈ 0.9 s in the hook, the descent and the climax reveal. Master −14 LUFS.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| music share | 0.94 | 0.94 | template.json → sound.music_share |
| confident sfx per minute | 11.3–13.1 | 11.3–13.1 | template.json → sound.sfx_per_min |
| hushes per film | 5–10 | 5–10 | template.json → sound.hushes_per_film |
| hush length (s) | 0.7–1.26 | 0.7–1.26 | template.json → sound.hush_s |

Bằng chứng: v01_shots_1.jpg#S020, v09_shots_4.jpg#S184, v04_shots_1.jpg#S033
Nên làm: anchor each effect to its motion key; duck the bed under the voice; place a hush before the biggest reveal
Không nên làm: let an effect cover a word; keep effect density flat through the film
Trong bộ dựng: `sound cue add --motion`, `sound silence`, `sound mix`, film `mix.py` bed

## 15. Nhịp đọc lời

Quick second-person narration from frame 0; speed is not flat: slower in the hook and the closer, fastest in the middle, slower again in the aftermath. Short sentences (median 7 words), three pause steps, a longer pause before each number; short unattributed character lines shown as bubbles.

| Số đo | Giá trị | Khoảng | Nguồn |
|---|---|---|---|
| words per minute (overall) | 156 | 153–161 | template.json → voice.wpm |
| pause between sentences (s) | 0.42–0.56 | 0.42–0.56 | template.json → voice.pause_sent |
| pause before number (s) | 0.52–0.9 | 0.52–0.9 | template.json → voice.pre_number |

Bằng chứng: v03_shots_2.jpg#S053, v04_shots_1.jpg#S033, v09_shots_3.jpg#S118
Nên làm: read the hook ≈ 136 wpm, the middle ≈ 160, the aftermath ≈ 147, the closer ≈ 133; keep sentences 6–8 words
Không nên làm: read the whole film at one speed; ask the viewer questions before the closer
Trong bộ dựng: `lines.json` + `voice make`, bubble layers in AE

## Công thức nhịp

Beat keys stay the studio's nine; each is mapped to a measured section (script-042 §A): hook = hook; explain = premise + pivot; benefit = upside; scale = scale; cost = turn and descent; crisis = climax and decision; ending = aftermath and coda; sting = closer; end-card = optional silent tail.

### hook

0 → ≈ 32 s: "you" mid-action in an ordinary place; the power goes off 1–3 times, each bigger; one hush; one place; fastest cutting

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 1.7–3.208 s | template.json → beats.hook.shot_s |
| chuỗi cỡ cảnh hay gặp | med → med → med; med → wide → wide; wide → med → wide | template.json → beats.hook.top_scales |
| tỉ lệ máy động | 0.942 | template.json → beats.hook.cam_moving |
| diễn xuất | 1.0 of person shots act | template.json → beats.hook.acting |
| đồ hoạ | inserts 0.0; labels, bubbles, pops | template.json → beats.hook.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 13.0 | template.json → beats.hook.sfx_per_min |
| nhạc | -10.8 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.hook.music_db |
| từ mỗi phút | 136.0 | template.json → beats.hook.wpm |

### explain

premise line (5–14 words) at ≈ 32 s, then the fixed pivot line at ≈ 36 s

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.092–3.733 s | template.json → beats.explain.shot_s |
| chuỗi cỡ cảnh hay gặp | med → wide → med; med → med → cu; ecu → cu → ecu | template.json → beats.explain.top_scales |
| tỉ lệ máy động | 0.929 | template.json → beats.explain.cam_moving |
| diễn xuất | 1.0 of person shots act | template.json → beats.explain.acting |
| đồ hoạ | inserts 0.0; labels, bubbles, pops | template.json → beats.explain.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 13.0 | template.json → beats.explain.sfx_per_min |
| nhạc | -10.8 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.explain.music_db |
| từ mỗi phút | 136.0 | template.json → beats.explain.wpm |

### benefit

upside montage to ≈ 22 %: a mini-scene every 11–14 s, opened by a time or place phrase, closed on a short punch; densest effects, no hushes

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.3–3.734 s | template.json → beats.benefit.shot_s |
| chuỗi cỡ cảnh hay gặp | wide → wide → wide; wide → med → wide; med → wide → med | template.json → beats.benefit.top_scales |
| tỉ lệ máy động | 0.924 | template.json → beats.benefit.cam_moving |
| diễn xuất | 1.0 of person shots act | template.json → beats.benefit.acting |
| đồ hoạ | inserts 0.012; labels, bubbles, pops | template.json → beats.benefit.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 15.4 | template.json → beats.benefit.sfx_per_min |
| nhạc | -10.4 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.benefit.music_db |
| từ mỗi phút | 160.0 | template.json → beats.benefit.wpm |

### scale

fixed scale signpost at ≈ 22 %, 2–7 audience rungs, the biggest number, the first fact aside, the climax venue planted; ends on a one-line irony

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.366–3.817 s | template.json → beats.scale.shot_s |
| chuỗi cỡ cảnh hay gặp | wide → wide → wide; wide → med → wide; med → wide → wide | template.json → beats.scale.top_scales |
| tỉ lệ máy động | 0.923 | template.json → beats.scale.cam_moving |
| diễn xuất | 1.0 of person shots act | template.json → beats.scale.acting |
| đồ hoạ | inserts 0.057; labels, bubbles, pops | template.json → beats.scale.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 13.6 | template.json → beats.scale.sfx_per_min |
| nhạc | -10.0 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.scale.music_db |
| từ mỗi phút | 160.0 | template.json → beats.scale.wpm |

### cost

turn at ≈ 40 % (a minor person pays, told calmly), then the long descent: 1–4 attempts at 53–72 %, the low point at ≈ 60–65 %, bed ≈ 2 dB lower, a few hushes

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.567–4.033 s | template.json → beats.cost.shot_s |
| chuỗi cỡ cảnh hay gặp | wide → wide → wide; wide → wide → med; wide → med → wide | template.json → beats.cost.top_scales |
| tỉ lệ máy động | 0.923 | template.json → beats.cost.cam_moving |
| diễn xuất | 0.905 of person shots act | template.json → beats.cost.acting |
| đồ hoạ | inserts 0.043; labels, bubbles, pops | template.json → beats.cost.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 11.2 | template.json → beats.cost.sfx_per_min |
| nhạc | -12.1 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.cost.music_db |
| từ mỗi phút | 160.0 | template.json → beats.cost.wpm |

### crisis

climax: the planted venue returns, the audience restated, a 2–5 sentence dilemma, then the decision at ≈ 82 % with a hush on the reveal

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.333–4.216 s | template.json → beats.crisis.shot_s |
| chuỗi cỡ cảnh hay gặp | med → med → wide; med → med → med; wide → wide → wide | template.json → beats.crisis.top_scales |
| tỉ lệ máy động | 0.945 | template.json → beats.crisis.cam_moving |
| diễn xuất | 0.971 of person shots act | template.json → beats.crisis.acting |
| đồ hoạ | inserts 0.013; labels, bubbles, pops | template.json → beats.crisis.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 8.7 | template.json → beats.crisis.sfx_per_min |
| nhạc | -11.0 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.crisis.music_db |
| từ mỗi phút | 158.0 | template.json → beats.crisis.wpm |

### ending

aftermath in quick time jumps, then a short quiet coda that replays a hook or upside action with the outcome reversed; slower read

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 2.516–4.067 s | template.json → beats.ending.shot_s |
| chuỗi cỡ cảnh hay gặp | wide → wide → wide; med → wide → wide; wide → wide → med | template.json → beats.ending.top_scales |
| tỉ lệ máy động | 0.933 | template.json → beats.ending.cam_moving |
| diễn xuất | 0.971 of person shots act | template.json → beats.ending.acting |
| đồ hoạ | inserts 0.026; labels, bubbles, pops | template.json → beats.ending.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 9.0 | template.json → beats.ending.sfx_per_min |
| nhạc | -10.0 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.ending.music_db |
| từ mỗi phút | 147.0 | template.json → beats.ending.wpm |

### sting

closer: one yes/no question of 8–13 words restating the premise over the last shot (a pull-back or a slow push), ≈ 133 wpm

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 4.858–5.475 s | template.json → beats.sting.shot_s |
| chuỗi cỡ cảnh hay gặp | last shot held; pull-back or slow push | template.json → beats.sting.top_scales |
| tỉ lệ máy động | 0.833 | template.json → beats.sting.cam_moving |
| diễn xuất | 0.971 of person shots act | template.json → beats.sting.acting |
| đồ hoạ | inserts 0.0; labels, bubbles, pops | template.json → beats.sting.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 9.0 | template.json → beats.sting.sfx_per_min |
| nhạc | -10.0 dB under voice, bed on, 123–137 BPM (low confidence) | template.json → beats.sting.music_db |
| từ mỗi phút | 133.0 | template.json → beats.sting.wpm |

### end-card

optional silent tail of ≤ 2 s on the last shot, no text (3 of 12 films)

| Dòng | Giá trị | Nguồn |
|---|---|---|
| độ dài cảnh (p25–p75) | 4.858–5.475 s | template.json → beats.end-card.shot_s |
| chuỗi cỡ cảnh hay gặp | last shot held; pull-back or slow push | template.json → beats.end-card.top_scales |
| tỉ lệ máy động | 0.833 | template.json → beats.end-card.cam_moving |
| diễn xuất | 0.971 of person shots act | template.json → beats.end-card.acting |
| đồ hoạ | inserts 0.0; labels, bubbles, pops | template.json → beats.end-card.insert_share |
| chuyển cảnh | hard cuts | template.json → transitions.cut |
| tiếng động mỗi phút | 0.0 | template.json → beats.end-card.sfx_per_min |
| nhạc | -10.0 dB under voice, bed tail, 123–137 BPM (low confidence) | template.json → beats.end-card.music_db |
| từ mỗi phút | 0.0 | template.json → beats.end-card.wpm |
