# Data Model: 045

Mọi dữ liệu là tệp JSON trong thư mục phim, viết nguyên khối (tạm rồi `os.replace`), có `base` (sha) để chống ghi đè như castnotes.

## BoardShot: `films/<f>/board/checks.json` → `shots.<S#>`
| Trường | Kiểu | Ghi chú |
|---|---|---|
| `still` | str | `board/S#.jpg` (960×540) |
| `at` | float | giây trong shot của khung chính (mặc định 0.4 × độ dài) |
| `src_sha` | str | băm nguồn (jsx/py, khối camera, cast). Khác băm thì ảnh cũ, cần dựng lại |
| `built_at` | iso | |
| `items` | {id: CheckResult} | 11 mục và các bẫy |
| `checked_at` | iso hoặc null | null = chưa chấm |

**CheckResult**: `{ok: bool, level: "block"|"remind", note: str, at: [x,y] | null (0–1), by: "claude"|"machine"}`

Danh sách mục (`boardcheck.ITEMS`):
| id | mức | máy đo? |
|---|---|---|
| `perspective` | block | không |
| `float_or_shadow` | block | worldcheck cho bóng tiếp xúc (Blender) |
| `hands_face_hero` | block | không |
| `continuity` | block | không |
| `same_size_angle` | block | có, từ shot_plan của hai shot liền kề |
| `our_character` | block | không |
| `read_1s` | remind | không |
| `light_source` | remind | worldcheck cho đèn có vật phát |
| `depth` | remind | không |
| `enough_objects` | remind | worldcheck (≥ 20 trong cảnh rộng) |
| `little_text` | remind | có, đếm lớp chữ |
| `trap:<slug>` | remind | không, từ TRAPS.md |

Luật thế giới: vi phạm là `remind`, riêng thiếu bóng tiếp xúc là `block`.

## Board: `checks.json` gốc
`{version: 1, shots: {...}, round: int, sent_at: iso|null, approved: {by, at, fingerprint}|null}`
- **Trạng thái**: `missing` (thiếu ảnh) → `unchecked` → `failing` (có lỗi chặn) → `clean` → `sent` → `approved`, hoặc quay về `failing` khi có ghi chú hay khi nguồn đổi (fingerprint lệch thì `approved` mất hiệu lực, như Cast).
- `history.jsonl`: mỗi dòng `{t, round, shot, item, ok, note}` ghi mọi lượt chấm và sửa (FR-004).
- `notes.json`: ghi chú ghim, dùng `pins.py` chung (như Cast và Animatic) với `{id, shot, x, y, text, by, replies[], done}`.

## Điểm duyệt
`points.POINTS` thêm `"board"` sau `"camera"`. `AE_ON` thêm `"board"` cho phim mới (R13). `steps.board_state(d)` trả `(state, detail)`. `voice make` và `ae draft` gọi `points.require(d, "board")`, từ chối với mã 2 và câu "Board chưa duyệt".

## CameraBlock: thêm vào `shot_plan.<S#>.camera` (xem contracts/camera-block.md)
| Trường | Kiểu | Mặc định |
|---|---|---|
| `move` | `"push"|"pull"|"pan"|"still"|"run-in"|"follow"` | như cũ |
| `path` | [{t, cx, cy, scale}] | chỉ dùng với `follow`, ≥ 3 điểm |
| `lag` | float giây | 0.12 |
| `float` | {amp: % chiều rộng, seed?: int} hoặc false | vắng = không có (phim cũ); phương án mới: {amp: 0.25} |
| `hits` | [{cue: str, kind: "shake"|"flash", amp, decay}] | [] |
| `source` | `"evidence"|"user-rule"|"owner"` | `evidence` cho kiểu học từ mẫu, `user-rule` cho float hoặc run-in mặc định |

## MotionResult: `animatic/motion.json`, `qc/tier4.json → measures.motion`, `my-styles/<s>/motion.json`
```
{mean, still_pct, shot_median, weak, weak_pct, shots: {S#: {mean, still_pct, weak: bool, hint: str|null}},
 mean_nocut, thresholds: {...}, pass: bool, failed: [rule...], source_sha, fps: 30, size: [320,180], measured_at}
```
Luật: `pass = mean > 4 ∧ still_pct ≤ 0.02 ∧ shot_median ≥ 3 ∧ weak_pct ≤ 0.05 ∧ (master) −15 ≤ LUFS ≤ −13 ∧ peak ≤ −1 dBTP`. Miễn: `qc/exceptions.json` có `{shot: "*", rule: "motion", reason, by: "owner"}`, chỉ người dùng tạo qua CLI hoặc app (Claude không tự miễn, như `qc depth`).

## SoundCue (sound/plan.json, thêm)
`offset_frames` (4–6, mặc định 5, chỉ cho neo `word`), `warn: "no_gap"|null`.

## MixReport: `sound/mix_report.json`
`{words: [{line, word, t, voice_db, bed_db, margin_db}], low: [...margin < 3], ok: bool}`

## WorldCheck: `blender/check/S#.json`
`{objects: int, wide: bool, unshadowed: [name], lights: [{name, visible_source: bool}], foreground_blur: bool, issues: [{rule, level, note}]}`

## Trap (tools/ae/TRAPS.md)
Mỗi mục là một `## <slug>: <tên>`, trong đó có các dòng `Nhận ra:`, `Tránh:`, `Mục:` (id 11 mục hoặc `motion` hay `sound`), `Nhóm:` (hình | chuyển động | âm thanh) và `Gặp lần đầu:` (tên phim).
