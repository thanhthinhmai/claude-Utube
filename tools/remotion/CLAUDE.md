# tools/remotion/: bộ máy Remotion (specs/044)

Dạng thứ hai của bộ máy trang web (hiến pháp 4.1.0 nguyên tắc VII). Remotion chỉ lo hình; kịch bản, giọng, tiếng, gói đăng là các bước sẵn có.

## Phim
- `films/<tên>/film.json` → `{"engine": "remotion", "slug", "fps"}`; tệp tập ở `episode/` (không ở gốc phim, tránh vòng liên kết), `public/` giữ `voice.wav`, `music.wav`, `sfx.wav`.
- `out/<slug>-raw.mp4` (hình + tiếng, khoá khung ở đầu mỗi shot), `out/<slug>-final.mp4` (master, tệp mới mỗi lần), `out/.prev/` (một bản raw trước), `out/.stills/`, `out/shots.json`, `out/build.json` (`kit_hash`, `film_hash`, `shot_hashes`).
- Thay đổi theo shot (specs/054): `film_hash` (khoá bundle) gồm mọi `episode/*.ts(x)`. Tệp trợ giúp của phim (mọi `episode/*.ts(x)` trừ `shots.tsx`, `index.tsx`, `parts.tsx`) được tách theo khai báo ở cột 0 (`const|let|function|type|interface|class|enum`, có hoặc không `export`; `film.helpers()`). Dấu của mỗi shot gồm dấu các khai báo mà mã shot với tới, kể cả qua khai báo khác. Phần còn lại của tệp (import, câu lệnh khác, danh sách tên) là phần chung, nên thêm hay bớt một khai báo là đổi cả phim. Sửa `macro` trong `inserts.tsx` thì chỉ các shot gọi `macro` là "đã đổi": tự soi, `render`/`fix` không nêu tên và `qc shots` cùng thấy.
- `.rm/` là sân khấu liên kết do `stage.py` dựng lại mỗi lệnh (có thể xoá): `src/engine` → `kit/`, `src/episodes/<slug>` → `episode/`, `public/<slug>`, `out/<slug>`, `library` → `$STUDIO_DATA/remotion`, `node_modules`. Bundle chạy với `resolve.symlinks=false`, `tsc` với `preserveSymlinks`.

## Lệnh (`sh bin/studio remotion …`, mã thoát 0/1/2/3/4/5 như `contracts/cli.md`)
- `new <phim> [--whatif | --template <tên>] [--from <wi-studio> --slug <slug>]` · `template save <phim> <tên> [--force]` · `template list` (specs/052) · `selfcheck <phim> [--init] [--set S3 "light=fail ghi chú"] [--pass S1,S2|all] [--json]` (specs/048) · `status [<phim>]` · `build <phim> [--shots] [--cpu]` · `render <phim> [--fresh] [--no-mix]` · `fix <phim> [S1,S2] [--no-mix]` · `uses <phim> <tên…>` · `wi <phim> <bước> …` · `frames <phim> <job.json>` (cho qc tầng 2).
- Template (specs/052, `templates.py`): `template save` lưu khuôn của một phim vào `my-styles/<tên>/` (app hiện như phong cách riêng: `style.json` có `source: "remotion-template"`, `STYLE.md` tự sinh, `styleframe.jpg` ghép ảnh xem trước). Khuôn ở `my-styles/<tên>/remotion/`: `film.json` (engine, fps, method), `episode/index.tsx` và `parts.tsx` chép nguyên, tệp trợ giúp (mọi `episode/*.ts(x)` khác trừ `shots.tsx`: máy quay, kiểu shot, cảnh chèn; specs/055) chép nguyên và liệt kê ở `template.json → helpers` cùng STYLE.md, `episode.json` chỉ `id, accent, voice, gaps, sound` (bỏ `events` gắn theo shot), `fx` và chương `{id, beat, title, mood}`, `preview/S<n>.jpg` (≤ 12 khung 480 px từ master, shot đầu tiên dùng mỗi phần). Không mang kịch bản, shot, chữ, giờ chương, tự soi, âm thanh hay hình của phim. Không ghi đè phong cách học được. `new --template` chép shot khởi đầu của `template/` rồi đè khuôn và tệp trợ giúp; `film.json → template` ghi tên. Kit không đổi.
- GPU bắt buộc (`probe`), trừ `config render software` hoặc việc online. Ảnh màu ra `yuv420p`/`bt709` để `fix` chép nguyên các shot không đổi.
- Dựng song song (specs/069): `render` vẽ nhiều đoạn cùng lúc, `fix` chia shot thành nhiều nhóm; mỗi đoạn hay nhóm một trình duyệt GPU riêng (`engine.run_parallel`: đóng gói một lần trước, rồi mỗi luồng một `render.mjs`). Số trình duyệt: `STUDIO_RM_WORKERS` cho một lượt, `sh bin/studio config render-workers <n>` (1–6) cho máy, mặc định 3 (≈ 1,9× so với 1; số đo ở `specs/069-render-parallel/research.md`); dòng `render:`/`fix:` in `workers N`. Nhiều tab trong một trình duyệt (`concurrency` của Remotion) không nhanh hơn vì chung một tiến trình GPU: giữ 1. Mỗi trình duyệt thêm là thêm một tiến trình GPU, nên vẫn dò khung đen, đứng hình sau mỗi bản dựng.
- `selfcheck` tính dấu các shot một lần cho mỗi lệnh (specs/069); trước đó `--pass all` tính lại cho từng shot, mất hàng giờ ở phim dài.
- Dùng lại (specs/050):
  - `render` giữ nguyên video thô khi kit, phần chung (`index.tsx`, `parts.tsx`, đầu `shots.tsx`, `timeline.json` trừ `audio`, `episode.json` trừ `sound`), độ dài shot và tỉ lệ đều giống lần trước, và lần trước dựng bằng GPU. Khi đó, không shot nào đổi thì không vẽ gì; có shot đổi thì chỉ vẽ các shot đó, như `fix`. Còn lại thì vẽ lại toàn phim, và dòng `(full: <lý do>)` cho biết vì sao. `--fresh` luôn vẽ lại toàn phim.
  - Tiếng được giữ ở `out/.cache/sound-<khoá>.aac`. Khoá gồm các tệp tiếng, âm lượng, độ dài phim, `kit/episode.tsx` và bản Remotion. Shot có `<Audio>` thì tiếng luôn dựng lại.
  - `build.json` ghi `reused`, `drawn`, `why_full`, `sound`, `frames_gen`.
  - `state <phim>` in JSON cho qc tăng dần.
  - Nháp → master: chạy `render --no-mix`, kiểm hết, gom tất cả vào một `fix`, rồi `render` (không vẽ lại gì, chỉ chạy master).
- `wi motiongrid` đọc video một lượt: cả phim 9 phút mất ~35 s. Kiểm chuyển động cho mọi shot được.
- `qc shots` của phim Remotion chỉ vẽ, đo và gán nhãn lại các shot đổi cùng shot kề bên, dựa vào số đo gốc riêng cho từng chế độ (`.check/shots/frames-video.json` khi cắt khung từ video thô, `frames-still.json` khi Remotion vẽ; specs/051) và `labels.json`. Một lượt qc trước khi `fix` không làm mất số đo gốc video; khung chỉ được dùng lại khi ảnh trên đĩa còn đúng là ảnh đã đo. Chạy đầy đủ khi phần chung, lời đọc, phong cách hay cách vẽ đổi, hoặc khi một fix phải mã hoá lại video. `qc shots --full` buộc đo lại cả phim. Khung Remotion vẽ ra trống hoặc đen (dải sáng < 80 hoặc trung bình < 3) được vẽ lại bằng trình duyệt mới, tối đa 2 lần, giữ bản nhiều nội dung nhất; vẽ lại y hệt thì đó là hình thật (luật `dark`/`flat` vẫn bắt); `qc shots` in dòng `redrawn N blank frame(s)` (specs/053, `blankcheck.py`).
- `wi … sfx` bỏ `ELEVENLABS_API_KEY` trừ khi `STUDIO_RM_PAID=1`; `wi … voice`: `voice.engine: "kokoro"` chạy `wi/take.py` (Kokoro + faster-whisper, Python của thư viện, miễn phí); mọi giọng khác là `wi/voice.py` (ElevenLabs) và cần `--yes`.

## Máy quay 3D (specs/065)
- `kit/cam/`: không xuất lại từ `kit/index.ts`. Phim import `'../../engine/cam'`; `kit/cam/**` chỉ tính vào `kit_hash` của phim có import (`film.uses_cam`, `kit_files(doc)`), nên phim cũ giữ nguyên dấu. `engine.bundle_key` thêm dấu của `root/*.ts*` cho phim dùng máy.
- Các phần:
  - `cam3d` (máy lỗ kim `Cam3 {pos, yaw, pitch, fov, focus, dof}`, gần nhất 0,25 m);
  - `path` (`camPath` cubic đơn điệu, `pathAt`, `shotOn`);
  - `roomcam` (phòng `makeRoom` cũ qua `roomWorld`/`applyRoomCam`, máy tự động `autoCam`, giữ chủ thể `keepAt`);
  - `card` (`cardPose`, `turnAngle`, `rigTurn`, `facingFrom`, `flipFrame`);
  - `world` (`Shoot`, `Plane`, `DepthStack` gộp nhoè theo độ sâu, `horizonY`);
  - `volume` (`VolumeDefs`, `CastShadow`, `useVolumeId`: khối là bevel của alpha mờ lệch về phía đèn và ngược đèn, tính theo đơn vị của rig, truyền id làm `rim` của rig; bóng sàn ngược đèn);
  - `mode` (`withCam(def, ep, {auto, volume, light})`, `useCamMode`, `addCamExtra`);
  - `probe` (`withProbe`);
  - `data` (`<Id>CamData`, `<Id>CamEdge` nền `#FF00FF`);
  - `board` (`<Id>Cam` 4 ô).
- `camcheck.py` + `remotion camcheck` (`out/camera.json` dùng lại khi dấu phim và kit không đổi; job `camdata` của `render.mjs` ghép các mảnh log; luật trong `tiers.RM_CAM_RULES`, miễn theo shot chỉ người dùng). `remotion camboard [--from --to] [--stills S…] [--scale]`.
- Bẫy:
  - Đường máy đi vòng (lượn) đổi chiều một trục giữa hai điểm khoá: đặt điểm khoá ngay chỗ đổi chiều, không thì `cam_reverse`.
  - Người đi ngang qua chủ thể không được lật hướng trôi của máy tự động giữa shot: `planShot` lấy hướng và cỡ trôi từ vị trí ở khung 0.
  - Khung ô Phim của bảng 4 ô khác khung phim thu nhỏ 1–2,3 điểm, chỉ ở mép nét vẽ (trình duyệt vẽ lại vector ở cỡ ô).

## What If (specs/048)
- `film.json → "method": "whatif"`: luồng 8 bước của template (skill `film-make`, mục "What If Remotion"). `render`, `fix` (shot nêu tên) và `wi … master` từ chối khi `selfcheck.json` (ở gốc phim, không ở `episode/` để không đổi `film_hash`) chưa đạt 11 điểm cho mỗi shot hoặc dấu shot đã đổi (mã shot trong `shots.tsx`, khung trong timeline, `parts.tsx` + `index.tsx`).
- `refs/`: năm tài liệu của template chép nguyên (formula, look, kit, sound, traps); `refs/README.md` có bảng đổi đường dẫn. Không sửa.

## Tập What If dài (specs/049)
- Phim What If có `chapters` trong `episode.json`. Mô-đun `longep.py`; `cli.py` chỉ chuyển hướng.
- Lệnh:
  - `wi <phim> voice [--yes] [--only C03]`: mỗi chương là một tập con trên sân khấu (`.rm/src/episodes/<slug>--c03` → `chapters/C03/{episode,public,out}`), `wi/voice.py` chạy nguyên. Mốc đầu câu được sửa theo năng lượng (`out/onset.json`, bản gốc `words_raw.orig.json`). Ghép với `gaps.chapter` 0,45 s → `public/voice.wav`, `episode/words.json`, `episode/chapters.json`.
  - `wi stills|board --chapter C03` · `selfcheck --chapter C03 | --pass C03`.
  - `wi music [--dry] [--fallback]`: đoạn `mood_<tâm trạng>` ở thư viện; bed `bed_<slug>` ở thư viện, được ghi vào `sound.clips` và `sound.music.clip`; kế hoạch bed ở `out/bed.json`.
  - `holds <phim>`.
- Luật nhịp: `rhythm.WHATIF_LONG`, áp khi phim What If dài > 60 s (`stylerefs.whatif_seconds`).
- Credit ghi ở `out/costs-long.json`; báo cáo giao ở `out/report-long.json`.

## Bẫy
- Không sửa `kit/` trong việc của khách; lỗi ở kit thì viết bản riêng trong `episode/parts.tsx`.
- Không sửa `wi/` (Q3: chép nguyên). Muốn đổi hành vi thì bọc ở `cli.py`.
- Thư viện tiếng (`$STUDIO_DATA/remotion/sfx`) do ElevenLabs sinh: không vào git, không vào bộ cài (research R9).
- Bộ cài: `npm ci --omit=dev` (~426 MB), giữ `@remotion/studio` vì bundler cần.
- `wi stills` đi qua `render.mjs` (composition `<Id>Board`), vì `wi/stills.mjs` bundle không có `resolve.symlinks: false` nên không thấy `./engine` của stage. `wi master` chỉ chuẩn âm lượng bản đã dựng (luôn `--skip-render`); hình dựng bằng `remotion render` (GPU).
- eleven_v3: khoảng lặng trước từ đầu câu bị tính vào mốc của từ đó, nên siết khoảng nghỉ (`gaps`) không ăn. Sửa mốc theo năng lượng tiếng ở `out/words_raw.json` rồi chạy lại `wi voice` (cache, không tốn ký tự).
- Khoá ElevenLabs có thể không có quyền đọc lịch sử (`spent_since` trả 401 sau khi đã có tiếng): báo credit theo số ký tự của kịch bản.
- Nhịp What If (specs/048): phim `method: "whatif"` dùng `rhythm.WHATIF` (shot 0,7–3,2 s, không luật cắt sau câu/shot câu cuối, lặng ≤ 40%) thay cho luật nhịp chung.
- Điểm Shots và kết quả qc plan/shots của phim Remotion chỉ tính phần làm nên hình (specs/054, `tiers.fingerprint`): `film.json`, `episode/*.ts(x)`, `words.json`, `chapters.json`, `timeline.json` trừ `audio`, `episode.json` trừ `sound`. Ghi HANDOFF.md, đổi tiếng, tệp trong `public/` hay `selfcheck.json` không làm Shots "đã đổi". Video thô vẫn được coi là khớp cho khung qc khi hình khớp (kit, phần chung, shot, độ dài, dấu shot, đủ cỡ), bất kể tiếng.
- Tập dài: `voice.py` trả mã ≠ 0 khi đọc lịch sử bị 401 dù tiếng đã lưu. `longep` xét chương đã đọc xong theo `voice_meta.json` (dấu khớp, có tệp), không theo mã thoát.
- Tập dài: `chapters/` nằm ngoài `episode/`, nên đọc lại giọng không đổi `film_hash`. Chỉ `words.json` và `chapters.json` của tập chính đổi.

## Theo một video mẫu (specs/067)
- `kit/follow.tsx` (`FollowMove`, `easeRef`, `Mv`, `FOLLOW_STILL`): không xuất từ `kit/index.ts`; phim import `'../../engine/follow'` (tệp sinh bởi `remotion follow --write`), và nó chỉ tính vào `kit_hash` của phim có import (`film.uses_follow`). Khối `follow` và `keys` của `episode.json` không vào `reuse_key` (không vẽ ra hình).
- `refdata.py` đọc bộ mẫu (`profile/<v>/shots.json`, camera, `lines.json`, `sfx.json`, `sets.json`); `follow.py` (ghi đè đo không tin được phải có `why`), `compare.py` (dùng `sl/camtrack.measure`), `strip.py`, `sbs.py` (CPU, ffmpeg), `keys.py` (`shot-words.json`, `wi plan` tự ghi), `soundsuggest.py` (chỉ tên và prompt của kho tiếng, không mở tệp âm thanh).

## Dáng đi nhìn thẳng (specs/068)
- `kit/walk.tsx` (`frontWalk`, `standFront`, `feetCrossed`): không xuất từ `kit/index.ts`; phim import `'../../engine/walk'`, chỉ tính vào `kit_hash` của phim có import (`film.uses_walk`). Sửa `rig.tsx` hay `kit/index.ts` thì mọi phim Remotion phải vẽ lại cả phim, nên dáng đi mới nằm ở tệp riêng.
- Quy ước chân của rig: `legL` gốc ở −17, `legR` ở +17; với `facing` 1, chân trái bật ra ngoài là `a` âm, chân phải là `a` dương. Cộng cùng một góc vào cả hai chân thì chân bắt chéo.
- Dáng đứng: `standFront(pose)` đặt chân thẳng lệch 3° ra ngoài (hai bàn chân cách nhau như mẫu) và bật `pose.toes` (giày nhìn thẳng xoè ra hai bên, trường tuỳ chọn trong `rig.tsx`; vắng thì vẽ như cũ). Áp một lần ở chỗ vẽ người của phim (vd. `P` trong `parts.tsx`). Gối gập, chân dạng rộng cố ý, người quay nghiêng thì giữ nguyên. `basePose` 5/−5 là chân khép khi `facing` 1 nhưng chân dạng khi `facing` −1.
