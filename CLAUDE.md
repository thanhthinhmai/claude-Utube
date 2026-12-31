# CLAUDE.md

**claude-Utube** là một xưởng phim cho Claude. Xưởng xây bằng **Spec-Driven Development** của [GitHub Spec Kit](https://github.com/github/spec-kit).

## Các luồng làm việc
Mỗi yêu cầu đi đúng **một** luồng:

| Người dùng muốn | Luồng |
|---|---|
| Làm một bộ phim, video, clip (theo phong cách thư viện hoặc phong cách riêng), kể cả kênh, chọn đề, gói đăng, sửa theo ghi chú phim | **Làm phim**: làm theo skill `.claude/skills/film-make/SKILL.md`. Không tạo spec cho từng phim |
| Học phong cách của một kênh YouTube, danh sách video hoặc file video mẫu | **Học phong cách**: làm theo skill `.claude/skills/style-learn/SKILL.md`. Không tạo spec |
| Xây hoặc sửa skill, công cụ, cấu trúc của xưởng | **Spec-kit** (các mục bên dưới) |

### Hướng dẫn cho người dùng (specs/057)
- `docs/guide/NN-<bài>.md` (tiếng Việt): làm việc với agent, dùng app, học một kênh, làm một video, video Remotion, quy trình tập dài như `thousand-days`, cập nhật app desktop. Trang Guide của app hiện đúng các tệp này. Người dùng hỏi "làm … thế nào" thì đọc bài liên quan trước; đổi quy trình thì sửa bài tương ứng (`tests/online/test_guide.py` chặn lệnh hay link không còn).

### Chạy app trên máy (specs/014, nền cho app desktop)
- `sh bin/studio app start` chạy cả xưởng (giao diện, proxy, worker) trên máy này, không cần Docker, rồi in `URL: http://127.0.0.1:<cổng>`. Dữ liệu nằm ở `~/.local/share/claude-utube` (đổi bằng `--data`), không ghi vào thư mục dự án. Lần đầu mở: tạo chủ xưởng, rồi đăng nhập tài khoản Claude của chính người dùng ở AI accounts.
- `app status` · `app stop` (còn việc đang chạy thì từ chối, `--force` để dừng) · `app models` (tải mô hình Whisper) · `app import` (chép `films/`, `my-styles/`, `channels/` của dự án vào app) · `app reset-password [email]` (chủ xưởng quên mật khẩu, specs/090; app không gửi link qua email).
- Khi app đang chạy, việc của luồng làm phim bằng chat (`job …`, `review …`) ghi vào sổ việc của app: xem và duyệt trên app; phim xong được chép (hard link) vào kho của chủ xưởng.

### Phim After Effects và Blender (specs/032, 038, hiến pháp 4.1.0 nguyên tắc VII)
- Mỗi phim một bộ máy chính: `films/<tên>/film.json` → `engine` `"page"` (vắng tệp) hoặc `"ae"`. Phim `"ae"` được có shot Blender (`shot_plan.<shot>.engine: "blender"`, script `films/<tên>/blender/S<n>.py`, bộ dựng chung `tools/blender/kit/`, `sh bin/studio blender status|config|build|plate`, `ae plan --suggest`); `ae build|fix|render` tự tách theo bộ máy rồi ghép theo khung; `qc depth` chặn shot gần hoặc nông hơn video mẫu (chỉ người dùng được miễn). Bộ dựng AE chung ở `tools/ae/` (`sh bin/studio ae build|fix|render|uses|status|new`); cầu nối AE trong app desktop; nút "Fix with Claude" của trang phim AE tạo việc `fix`. Chi tiết: mục "Phim After Effects" của skill `film-make`, `tools/CLAUDE.md`, `desktop/CLAUDE.md`.
- Điểm duyệt Cast (specs/034): giữa Script và Voice, mỗi nhân vật có bảng mẫu do rig AE vẽ (`sh bin/studio ae sheet`, `cast …`); ghim ghi chú rồi "Send notes to Claude"; nhân vật chưa duyệt chặn `voice make`. Nhân vật đã duyệt lưu vào kho Cast của kênh (trang Cast trong app, chỉ khi app chạy), rig có bản mới thì xem trước rồi cập nhật.
- Điểm duyệt Animatic (specs/035): giữa Voice và Sound, bản nháp ¼ cỡ có giọng thật (`sh bin/studio ae draft`), độ dài shot ở `timing.json`, phần trăm lặng (ngưỡng 20%) và đề xuất khớp giọng (`animatic fit|accept|undo`), ghim ghi chú trên clip rồi "Send notes to Claude"; `ae render` chờ Animatic được duyệt. Chi tiết: `tools/ae/ANIMATIC.md`.
- Âm thanh theo shot (specs/037): `sh bin/studio sound lib|key|cue|silence|shot|plan|mix|notes …`. Kho tiếng trên máy (gói Sonniss GDC, ngoài git, chỉ cho phim của chủ xưởng) + Freesound chỉ CC0 lấp chỗ thiếu; tiếng neo vào chuyển động của shot (`animatic/keys.json`), câu/từ, hoặc mốc shot, tính lại khi thời lượng đổi; tắt/bật tiếng từng shot (`sound shot off|on`). `learn sfx` (cần `deps sound`) học tiếng từ video mẫu: `actions` chỉ ghi chỗ chắc, chỗ có thể vào `hints`, hình quyết định. **Không bao giờ** đưa âm thanh có tiếng Sonniss vào mô hình AI nào. Chi tiết: `tools/ae/SOUND.md`.
- Máy quay theo shot (specs/039): `learn camera <bộ mẫu>` học máy quay từng shot mẫu (zoom 2D có ease, trôi, thị sai, chuyển cảnh); điểm duyệt Camera giữa Cast và Voice: `sh bin/studio camera suggest|stills|choose|note|retime|fit …` đưa 2–3 phương án có bằng chứng và ảnh ¼ cỡ cho mỗi shot, chọn và ghim ghi chú trên app; `qc camera` so bản dựng với phương án đã chọn (miễn theo shot chỉ người dùng). Máy quay theo phương án có bằng chứng, không theo cảm nhận.
- Góc máy theo ngữ pháp cắt (specs/043): `blocking.json` (chỗ đứng, đường 180°, hướng máy) → `sh bin/studio angles map|suggest|choose|plates|place|board`; `learn grammar <bộ> --write <style>` đo bước đổi cỡ, góc, cặp chuyển của video mẫu; `qc angles` chặn vượt đường 180°, nhảy hình (luật 30°), lật hướng nhìn/hướng đi (miễn chỉ người dùng). Storyboard trên app: nút Storyboard ở trang Camera.

### Phim Remotion (specs/044, hiến pháp 4.1.0 nguyên tắc VII)
- Dạng thứ hai của bộ máy trang web: `film.json` → `engine: "remotion"`; phim giữ `episode/` (`shots.tsx`, `timeline.json`, `episode.json`, `words.json`) và `public/`, bộ dựng chung ở `tools/remotion/kit/`, bước What If nguyên bản ở `tools/remotion/wi/`. Không trộn với AE trong một phim.
- `sh bin/studio remotion new|build|render|fix|uses|status|wi …` (cài: `deps remotion`): `render` toàn phim trên GPU (rơi về software thì dừng, mã 3), `fix <phim> S20,S25` chỉ dựng các shot đó rồi ghép theo khung, giữ một bản trước. Master ra tệp mới; bản trên app chỉ đổi qua `film replace` khi người dùng duyệt. `qc plan|shots`, `shots export`, Fix with Claude dùng chung. Chi tiết: mục "Phim Remotion" của skill `film-make`, `tools/remotion/CLAUDE.md`.
- What If theo template 8 bước (specs/048): `remotion new <phim> --whatif`, tri thức ở `tools/remotion/refs/`, tự soi 11 điểm bằng `remotion selfcheck` (chặn `render`/`fix`/`wi master` khi chưa đạt); tự duyệt điểm, chỉ dừng hỏi credit ElevenLabs ở Voice và Sound; mặc định 15–25 s. Chi tiết: mục "What If Remotion" của skill `film-make`.
- Tập What If dài (specs/049): một phim nhiều chương (`episode.json` → `chapters`). Giọng đọc theo chương, có cache, rồi ghép (`wi voice`). Luật nhịp dài: 90 s đầu ≥ 27 cắt/phút, phần sau ≥ 13, shot ≤ 12 s. Storyboard và tự soi theo chương (`--chapter`, `--pass C03`). Nhạc theo tâm trạng (`wi music`), `remotion holds`, `out/report-long.json`. Chi tiết: mục "Tập What If dài" của skill `film-make`.
- Máy quay 3D (specs/065): `withCam(…)` trong `episode/index.tsx` (template `bright-life` bật sẵn) → phòng quay bằng máy theo mét (`kit/cam/`), người xoay theo máy, có bóng và khối; dựng máy trước: đường máy theo cảnh (`camPath`/`shotOn`) → `remotion camboard <phim>` (bảng 4 ô) → `remotion camcheck <phim>` → diễn xuất → `render`. Không có `withCam` thì phim y hệt trước.
- Theo một video mẫu (specs/067): `learn captions|lines <bộ mẫu>` (phụ đề YouTube → câu theo shot mẫu) → `episode.json` `follow` → `remotion follow <phim> --write` (máy từ số đo shot mẫu) → `remotion compare|strip|sbs` → `keys` + `qc plan` (`rm_key_word`: hành động 0–4 khung sau từ) → `remotion sound-suggest`. Lên app: `film pull` rồi `film push` (từ chối khi app có sửa chưa kéo về), không chép tay. Chi tiết: mục "Theo một video mẫu" của skill `film-make`.
- Board trước video (specs/073): phim Remotion mới có `film.json → "board": true`; `board build <phim> [--chapter C01]` vẽ ảnh lật 5 khung mỗi shot trên GPU, Claude soi 15 mục (11 What If + 4 vật lý), chủ xưởng ghim ghi chú và duyệt trên app; `remotion render|fix` chờ Board.
- Quy trình đầy đủ trên app (specs/076): `film.json → "workflow": "full"` (`remotion workflow on|off <phim> [--from <phim nháp> --map Characters=cast,Sets=sets]`). Các bước Script → Voice → Design (Cast/Sets/Props: `design suggest|build|status|send|note`, `episode/design.tsx`) → Board theo phần (chương, 45–90 s) → Video theo phần (`remotion part <phim> <phần>`, `video status|send|note`) → Sound → Master ghép từ các phần (`remotion master <phim> --from-parts`) → Publish; mỗi bước duyệt, ghim ghi chú kèm ảnh, "Send notes to Claude" trên app. Đợt 2 (`remotion workflow on <phim> --v2`, `film.json → "workflow_v": 2`; New film → Remotion trên app bật sẵn): Animatic (`remotion animatic build|status|note`, mỗi shot một khung chính giữ đúng nhịp lời, có nhạc tạm) → Camera theo cảnh (`remotion camera scenes|measure|status|send|note`: Claude viết đường máy bằng lời, xưởng đo máy thật và in bằng lời bên cạnh, lệch thì khoá nút duyệt; bảng máy 2D hoặc 3D; cảnh duyệt vào sổ máy `camera-book/` của cả xưởng, vào git) → Actions (`remotion actions suggest|build|status|send|note`, khai ở `episode/actions.json`, ảnh lật 5 khung của shot mẫu; duyệt một lần cho mọi shot có động tác đó, đổi helper thì hỏi lại) → Board. Phim v1 giữ "soon". Việc chat sang app: `job adopt <việc> [--yes]` (chỉ khi chủ xưởng đồng ý). Phim không bật thì như cũ.
- Agent duyệt (specs/077): `sh bin/studio reviewer on|off|status <phim>` (hoặc ô trên New film → Remotion và khung Reviewer của trang việc). Mỗi review request của một bước được một lượt Claude Opus độc lập xem, chấm theo bảng kiểm `tools/runner/checklists/<bước>.md` (kỹ thuật, UI/UX, tay nghề). Kết quả: tự duyệt (`source: reviewer`), ghim ghi chú "Reviewer: …" rồi gửi Claude (tối đa 2 vòng), hoặc hỏi chủ xưởng. Không tiêu credit, không miễn qc, không trả lời câu hỏi, không nghe tiếng. Chủ xưởng thắng, huỷ được bằng "Undo reviewer approval". Worker: `run_reviews` → `tools/runner/reviewer.py`. Autopilot (specs/078): `reviewer autopilot on|off <phim>` (ô "Autopilot" ở khung Reviewer): quyết thay chủ xưởng khi agent duyệt hỏi, theo đề xuất của agent (duyệt khi mọi mục đạt và đề xuất là duyệt, nếu không thì gửi Claude kèm lời dặn dựng lại bước stale trước), tối đa 3 lần mỗi bước kể từ lần duyệt gần nhất; không trả lời câu hỏi (credit), không miễn qc, không `film replace`. `tools/runner/autopilot.py`, worker `run_autopilot`.
- Đường dựng nhanh (specs/082, 083, 084): `film.json → "renderer": "fframes"` → video vẽ bằng fframes trên GPU bên Windows (Node dựng SVG từ kit, không Chrome, mã hoá NVENC), nhanh khoảng 4–5 lần. Phim Remotion mới tự ghi `fframes` khi máy dùng được (`remotion new --renderer …` để chọn, `remotion renderer <phim> [x]` để xem/đổi, ô trên New film và nút trên bảng Video của app); phim cũ giữ nguyên. App Windows mang sẵn studio-ff + FFmpeg LGPL; tự build vẫn được (`sh bin/studio fframes status|config|build|fonts`). `remotion ffcompare <phim>` so với Remotion. Mọi hình của phim fframes (Design, Animatic, Camera, Actions, Board, ảnh kiểm, video) đều vẽ bằng fframes, không mở Chrome; chỉ tiếng do code phim phát còn qua Remotion. Lượt vẽ thứ hai chờ lượt đầu (tối đa 10 phút). Máy không phải Windows + WSL hay xưởng nhóm thì dùng Remotion. Chi tiết: `tools/fframes/CLAUDE.md`.
- Nền Blender cho phim Remotion (specs/085): bối cảnh viết ở `films/<phim>/blender/sets/<tên>.py` (`views(v)`, `build(k, variant)`), `sh bin/studio remotion plates <phim> [góc …] [--status] [--force]` vẽ bằng Cycles trên GPU và ghi `public/plates/`, `episode/plates.ts`; shot dùng `<Plate>` và `at()` của `kit/plate.tsx`. Chạy từ chat hoặc trong việc của app (specs/087), chỉ trên máy chủ xưởng. Không dùng cùng `withCam`, không lưu thành template. Chi tiết: `tools/remotion/CLAUDE.md`.
- Người phẳng trong bối cảnh 3D (specs/086): cảnh viết ở `films/<phim>/episode/stage/S<n>.tsx` (`stage({place, cam, cast, props, touch, events})`, bộ dựng `tools/remotion/kit/stage/`), bối cảnh ở `blender/sets/<nơi>.py`; `sh bin/studio remotion stage <phim> [S1,S2] [--check | --draft | --status]` tính tư thế, soi lỗi (tay rời đồ, đồ lơ lửng, nhảy dáng, sai qua chỗ cắt…), rồi Blender dựng người và bối cảnh cùng một khung trên GPU và ghi `public/plates/stage/`; shot dùng `<Stage view={P.stage_S1} t={t} />`. Chỉ trên máy chủ xưởng, từ chat hoặc trong việc của app. Phim mới dùng bộ nhân vật `kit/stage2/` (specs/092: ngón tay, khuỷu, dáng đi nghiêng; người khác nhau ở dáng, áo, tóc, tay nghỉ), phim cũ giữ `kit/stage/` và giữ nguyên hình. Cách làm: mục "Người phẳng trong bối cảnh 3D" của skill `film-make`; chi tiết: `tools/remotion/CLAUDE.md`.
- Vẽ nhanh hơn cho phim người phẳng (specs/089): phim mới 25 khung/giây, `samples: 16`, lớp người vẽ cùng lúc với Blender (khoảng 0,5 giây mỗi khung); `remotion stage --probe` soi bối cảnh trước khi vẽ (`set_sky|set_dark|set_burnt` chặn, miễn chỉ người dùng); phim quy trình đầy đủ > 90 giây chờ duyệt Video phần đầu rồi mới vẽ đủ khung phần còn lại; Design không chờ cảnh; một lượt chạy của việc app được 60 phút + 10 phút mỗi phút phim. Chi tiết: `tools/remotion/CLAUDE.md`.
- Blender trong app (specs/087): việc của app không tự mở Blender hay fframes; `remotion stage|plates` trong việc xin lõi dựng theo **tên cảnh** qua proxy (`/internal/draw`, `tools/blender/drawclient.py`), worker mở tiến trình con `tools/blender/drawrun.py` (sổ yêu cầu và luồng dựng: `tools/blender/draws.py`). Bối cảnh của phim phải qua bộ soi `tools/blender/safeset.py` (không import, không class, chỉ `k`, phép tính, danh sách). Khoá GPU chung có thứ tự ở `tools/fframes/ff.py`. New film → Remotion → "Flat characters in 3D sets" (`remotion new <phim> --look stage`, phim mẫu ở `tools/remotion/template-stage/`), Settings → Blender. Chi tiết: `tools/remotion/CLAUDE.md`.
- Remotion 4.0.530 theo Remotion License (miễn phí cho tổ chức ≤ 3 người), ghi ở `CREDITS`; lên bản 5 phải đi spec-kit.

### Phương pháp What If cho phim AE (specs/045)
- Phim `film.json` `method: "whatif"`: điểm duyệt **Board** giữa Camera và Voice (ảnh khung chính mọi shot trên nền Blender thật, Claude tự soi 11 mục theo `tools/ae/TRAPS.md`, sửa đến sạch rồi người dùng duyệt; Animatic chờ Board): `sh bin/studio board build|check|status|send|note …`.
- **Cổng chuyển động** đo như bảng của người dùng (snowed-in v3, draw-real v2): trung bình > 4, khung đứng yên ≤ 2 %, trung vị theo shot ≥ 3, shot yếu ≤ 5 %, master −14 ± 1 LUFS và đỉnh ≤ −1 dBTP; đo sớm ở `animatic motion`, chặn ở `qc motion` (tầng 4); chỉ người dùng được miễn.
- Máy quay run-in, follow, float, rung/chớp neo vào tiếng (`camera float|hit`); máy Blender đứng yên, plate vẽ dư mép; `blender check` luật thế giới; `blender plate --fx`; kit chuyển động `tools/ae/kit/motion.jsx`; luật âm thanh 4–6 khung sau từ và giọng ≥ 3 dB (`sound check`). Chi tiết: `tools/CLAUDE.md`, `tools/ae/TRAPS.md`, `tools/ae/SOUND.md`.

### App desktop, bộ cài, license, Client (specs/015–018)
- 015: vỏ Electron trong `desktop/`, chỉ gọi `sh bin/studio app …` (macOS chạy thẳng, Windows qua WSL2). 016: bộ cài chứa sẵn phần lõi. 017: máy chủ license `tools/license/`, lease Ed25519, tự cập nhật. 018: chế độ Host/Client, ghép đôi bằng mã một lần.
- Tự cập nhật (specs/059): máy Host tải bản mới từ GitHub Releases bằng token của chủ xưởng (khay › Updates…, mã hoá, chỉ trên Host) hoặc tệp chép tay vào thư mục releases; Client lấy qua cổng chia sẻ. Không cần máy chủ license.
- Chi tiết (lệnh chạy khi phát triển, test, phát hành, khoá) ở `desktop/CLAUDE.md`. Khoá riêng ký license **không bao giờ** vào repo hay vào chat.

## Luật bắt buộc
- Đọc `.specify/memory/constitution.md` trước khi lập kế hoạch hoặc viết code. Hiến pháp có hiệu lực cao nhất.
- Trước khi làm, **chọn mức quy trình** theo bảng dưới và báo cho người dùng một dòng, ví dụ: "Mức: Nhẹ, vì chỉ sửa 2 file". Người dùng có thể yêu cầu đổi mức.
- Ở mức Nhẹ và Đầy đủ: không viết code khi spec và plan chưa được người dùng duyệt.
- Chạy từng lệnh một. Sau mỗi lệnh, dừng lại tóm tắt kết quả và chờ người dùng duyệt.
- Chỗ nào chưa rõ thì hỏi, không đoán.
- Không sửa file nào trong `lib/` (hiến pháp VI). Muốn dùng phiên bản thư viện mới thì đổi `library.lock` theo quy trình spec-kit.

## Chọn mức quy trình (để tiết kiệm token)

| Mức | Khi nào | Các bước |
|---|---|---|
| **Trực tiếp** | Sửa bug nhỏ đã rõ nguyên nhân, đổi chữ hoặc CSS, đổi cấu hình; ≤ 1–2 file và không đổi hành vi chính | Sửa luôn, chạy test hoặc chạy thử, báo kết quả. Không tạo spec |
| **Nhẹ** | Tính năng nhỏ, ~1–5 file, yêu cầu đã rõ, không đổi dữ liệu hay API dùng chung | `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement` |
| **Đầy đủ** | Tính năng hoặc ứng dụng mới, game hoặc module mới, đổi dữ liệu hoặc API, yêu cầu còn mơ hồ, hoặc người dùng yêu cầu | Cả 7 bước ở bảng dưới |

Quy tắc nâng mức:
- Đang ở mức Trực tiếp mà thấy cần sửa hơn 2 file hoặc đổi hành vi chính → dừng lại, đề xuất chuyển sang mức Nhẹ.
- Đang ở mức Nhẹ mà spec còn từ 2 chỗ `[NEEDS CLARIFICATION]` trở lên, hoặc tasks vượt khoảng 15 việc → đề xuất chuyển sang mức Đầy đủ.
- Đang không chắc giữa hai mức → chọn mức cao hơn.

Ở mức Nhẹ:
- Spec chỉ cần user story P1, yêu cầu chính và tiêu chí thành công đo được.
- Bỏ qua `research.md` và `contracts/` nếu không cần.
- Sau khi implement, tự đối chiếu nhanh với tiêu chí thành công thay cho `/speckit-converge`.

Mẹo chung để tiết kiệm token:
- Chỉ dùng `/speckit-checklist` khi người dùng yêu cầu.
- Mỗi tính năng nên làm trong một phiên mới.
- Đọc tài liệu theo từng phần cần thiết, không đọc lại cả file khi không cần.

## Quy trình đầy đủ
| Bước | Lệnh | Kết quả |
|---|---|---|
| 1 | `/speckit-specify <mô tả>` | `specs/NNN-x/spec.md` + nhánh mới |
| 2 | `/speckit-clarify` | Câu hỏi làm rõ, câu trả lời được ghi vào spec |
| 3 | `/speckit-plan <công nghệ>` | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` |
| 4 | `/speckit-tasks` | `tasks.md` |
| 5 | `/speckit-analyze` | Báo cáo mâu thuẫn (chỉ đọc) |
| 6 | `/speckit-implement` | Code |
| 7 | `/speckit-converge` | Thêm task cho phần còn thiếu. Lặp lại 6–7 đến khi `Converged` |

Lệnh phụ: `/speckit-checklist <lĩnh vực>` tạo checklist kiểm tra chất lượng spec (UX, bảo mật…). `/speckit-constitution` dùng để sửa hiến pháp.

## Cấu trúc
- `bin/studio`: mọi lệnh của xưởng, xem `sh bin/studio --help`; lệnh làm phim ở skill `film-make`. Test: `sh tests/run.sh`, `sh tests/render/run.sh`, `sh tests/learn/run.sh`, `sh tests/ui/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/online/run.sh`, `sh tests/license/run.sh`, `sh tests/ae/run.sh`, `sh tests/remotion/run.sh` (bài chạy thật, tốn tiền: `sh tests/online/live.sh`)
- `tools/`: công cụ tự viết (`studio/` giao diện và API, `runner/` worker, proxy, agent của chế độ online, `filmcheck/` kiểm phim và gói đăng, `render/` dựng hình, `style-learn/` học phong cách, `license/`); chi tiết ở `tools/CLAUDE.md`
- `library.lock`: phiên bản thư viện đã ghim; `lib/lemo-opuscar/`: thư viện (không vào git, không sửa)
- `channels/`: hồ sơ kênh của chính xưởng và bài học (vào git, specs/012) · `people/`: thư viện người thật (hình vẽ và duyệt vào git, ảnh tham chiếu trong `.sheet/` không vào git; `tools/filmcheck/people.py`, specs/028) · `my-styles/`: phong cách riêng (vào git) · `films/`: phim (không vào git) · `references/`: video tham chiếu (không vào git) · `tools/`: công cụ tự viết
- `desktop/`: app desktop (Electron, specs/015) · `CREDITS`: giấy phép của phần mềm bên thứ ba
- `.specify/memory/constitution.md`: hiến pháp
- `.specify/templates/`: mẫu cho spec, plan, tasks, checklist
- `.specify/scripts/bash/`: script tạo nhánh và thư mục tính năng
- `.claude/skills/speckit-*/`: các lệnh `/speckit-*`
- `specs/NNN-ten-tinh-nang/`: tài liệu của từng tính năng
