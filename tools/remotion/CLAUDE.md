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
- `film.json → "method": "whatif"`: luồng 8 bước của template (skill `film-make`, mục "What If Remotion" ở `what-if.md`). `render`, `fix` (shot nêu tên) và `wi … master` từ chối khi `selfcheck.json` (ở gốc phim, không ở `episode/` để không đổi `film_hash`) chưa đạt 11 điểm cho mỗi shot hoặc dấu shot đã đổi (mã shot trong `shots.tsx`, khung trong timeline, `parts.tsx` + `index.tsx`).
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

## Diễn xuất v2 (specs/072)
- `kit/acting.tsx` (`withActing`, `liven`, xuất lại `actface`), `kit/actface.ts` (hàm thuần: `mouthAt`, `blinkAt`, `dartAt`, `browAt`, `nodAt`, `breathAt`, `shiftAt`, `accentAt`, `faceBlend`, `nameLook`; hook `useActing` của `Hero`), `kit/actctx.ts` (context, giá trị theo lượt vẽ cho hàm thường). Không xuất từ `kit/index.ts`; phim import `'../../engine/acting'`.
- `rig.tsx` chỉ được **chèn** dòng có đuôi `// act` hoặc khối `// act:begin … // act:end`. Phim không dùng acting tính `kit_hash` với `rig.tsx` đã bỏ các dòng đó (`film._kit_bytes`) và không tính ba tệp acting, nên dấu cũ giữ nguyên, không phải vẽ lại cả phim. Sửa dòng cũ của `rig.tsx` là đổi dấu của mọi phim. Test: `tests/remotion/test_acting.py` (rig không context vẽ y hệt bản đã bỏ dòng `act`).
- Thứ tự vẽ: `Hero` gọi `useActing` rồi `Face` đọc `takeFace()` ngay sau (React vẽ con của một Hero trước Hero kế). `poseOf` (hàm thường) đọc `getCur()` do bọc shot đặt khi vẽ.
- `acting.py` (`remotion acting`): probe Node trên hàm của kit; sheet 12 khung 6 fps ô 640 px; nhãn độc lập (Opus, chỉ Read) ghi **trạng thái từng khung** (miệng, mắt, lông mày, mã đầu, mã thân) rồi code đếm số lần đổi. Đừng bảo mô hình tự đếm trên ô nhỏ: lần đầu (24 khung, ô 320 px) nó đếm 3 lần đổi miệng/giây trên master không có miệng động. `actlearn.py` (`remotion acting-learn`). `sbs.py --shots` cho một đoạn.

## Board: ảnh lật trước video (specs/073)
- Điểm `board` cho phim Remotion: bật khi `film.json → "board": true` (`remotion new` ghi) hoặc `points <phim> on board`; phim cũ không có cờ thì như trước. `render` và `fix` gọi `_board_gate` (`points.gate(d, "board")`).
- Dùng chung mã Board của AE (`tools/filmcheck/board.py`, `boardcheck.py`, `boardcli.py`, sổ ghi chú pins, khung Board của app): `board.film()` trả doc giả `{engine: "remotion", shots, dir, rm}`; `src_sha` của shot = dấu tự soi (`selfcheck.sigs`), giữ ở `board/.sigs.json` theo khoá là nội dung `episode/*.ts(x)|*.json` (tính dấu mất vài phút với phim 300 shot).
- `flipbook.py`: 5 khung (4–6 qua `episode.json → board.frames`) mỗi shot qua `remotion frames` (GPU, cắt từ video thô khi còn mới), ghép thành dải `board/S#.jpg` ô 480 px có số khung. Mục kiểm `boardcheck.RM_ITEMS` (11 điểm What If + `contact|cause|task|place` chặn); điểm What If ghi vào `selfcheck.json` cùng dấu.
- Không sửa `refs/` để thêm 4 điểm vật lý: chúng nằm ở `boardcheck.RM_ITEMS` và skill `film-make`.

## Board theo phần (specs/075)
- `episode.json → board.parts`: `"chapters"`, hoặc dải shot theo thứ tự timeline `{"P1": "S1-S60", "P2": {"shots": "S61-S120", "title": "…"}}`. Vắng thì Board một khối như specs/073. Shot thiếu hay trùng: `BoardError(code="parts")`, cổng chặn.
- `tools/filmcheck/boardparts.py`:
  - dấu mỗi phần = danh sách shot + `src_sha` và kết quả soi của shot trong phần + ghi chú mở của chúng, nên sửa phần khác không làm phần đã duyệt cũ;
  - lượt gửi ở `board/checks.json → parts.<id>`;
  - lần duyệt ở `checks.json → reviews.approved["board@<id>"]`.
- `points.state(board)` của phim chia phần là `approved` khi mọi phần đã duyệt. `points.approve(board)` duyệt mọi phần đang sạch.
- `remotion fix` gọi `_board_gate(doc, shots)`: chỉ chờ các phần chứa các shot đó.
- Lệnh: `board parts`, `board status|send --part`, `point approve … board --part`.
- App: nhóm theo phần, op `board-part-approve`.
- Dấu đổi mà hình không đổi (FR-011): lúc duyệt, `board/.approved/<phần>.json` lưu bản xám 1/12 của mỗi ảnh. Khi mọi ảnh của phần đã vẽ lại, soi và ghi chú như cũ, ảnh khớp (lệch tối đa 12, trung bình ≤ 1) thì lần duyệt chuyển sang dấu mới (`carried_at`). Sửa tệp dùng chung chỉ cần `board build` lại các shot rồi chấm lại.
- Video từng shot (FR-012): `board clips <phim> [S…]` cắt `board/clips/S#.mp4` từ `out/<slug>-raw.mp4` (chỉ shot có dấu trong `build.json → shot_hashes` khớp code hiện tại; video câm thì lấy `public/voice.wav`); app hiện trình phát dưới dải ảnh lật. Động tác (tung xu, rửa bát) phải xem bằng clip: ảnh lật 5 khung bỏ lọt cú tung dài 10 khung.
- Test: `tests/remotion/test_board_parts.py`.

## Dáng người lớn và kiểu áo (specs/074)
- `kit/build.tsx`: Look có thêm `build: 'kid'|'adult'|'elder'` (đầu thu quanh cổ 0,7 / 0,72, vai rộng; người già đầu đưa ra trước), `top: 'hoodie'|'sweater'|'cardigan'|'dress'` (váy đi theo hai đầu gối nên ngồi, bước vẫn đúng), `bald: true` (tóc bông bạc quanh tai và gáy), `shirt` (áo trong của cardigan). Dùng qua `adult(look, top)`, `elder(look, top)` của `'../../engine/build'`; vẽ người lớn ở khoảng 1,4 lần tỉ lệ của trẻ: đầu ra cỡ đầu trẻ, người cao khoảng 1,3 lần. `headAt(pose, look)` cho tâm đầu đúng theo dáng; `joints`, `handR/handL`, `LEG_LEN` không đổi.
- `rig.tsx` chỉ được chèn dòng có đuôi `// build` (TS) hoặc `{/* build */}` (JSX); đầu được bọc bằng `HeadWrap` (không có dáng thì là fragment, markup y hệt). Phim không dùng (`film.uses_build`: import `engine/build`, hoặc ghi `build:`, `top:`, `bald: true` trong `episode/`) băm `rig.tsx` đã bỏ các dòng đó và không tính `build.tsx`, nên giữ dấu cũ. Test: `tests/remotion/test_build.py`.

## Quy trình đầy đủ trên app (specs/076)
- `film.json → "workflow": "full"` bật các bước `workflow.STEPS` (`tools/filmcheck/workflow.py`): Script, Voice, Design, Animatic, Camera, Actions, Board, Video, Sound, Publish. Animatic, Camera, Actions chỉ mở ở phim `"workflow_v": 2` (`workflow.BUILT2`, `points.rm_camera`); phim v1 ghi "soon" như cũ (R15).
- **Animatic** (`filmcheck/rmanimatic.py`): khung chính mỗi shot qua `remotion frames` (GPU, rộng 960, dùng lại theo sig shot), giữ đúng số khung, ghép ffmpeg concat với `public/voice.wav` + nhạc −16 dB → `animatic/animatic.mp4`; dấu = timeline + sig + âm thanh; ghi chú theo giây → shot (`animatic/rmnotes.json`).
- **Camera** (`rmcamplan.py` kế hoạch bằng lời theo cảnh trong `episode/camera-plan.json`; `rmcammeasure.py` đo: 2D 8 khung mỗi shot + `camtrack`, không tin được khi trôi > 400 px hoặc zoom > 60 %; 3D từ `out/camera.json` + `remotion camboard --out` mỗi cảnh; `rmcamera.py` trạng thái, duyệt `camera@K01`, `gate_shots` cho `remotion part`; `camerabook.py` sổ máy `camera-book/` ở gốc xưởng, `STUDIO_HOME_DIR` khi app chạy).
- **Actions** (`rmactions.py`): `episode/actions.json` (tệp riêng: không vào dấu Voice/Shots); `suggest` từ act literal + helper chữ thường mà shot gọi thẳng (≥ 2 shot, ≤ 60 % số shot); dấu = khai báo + sig shot mẫu + mã các helper trong `how`; ảnh lật 5 khung rộng 384 + clip cắt từ video (`board.cut_clips`); duyệt `actions@<tên>`; `unapproved_shots` cho Board theo phần. Điểm `design`, `video` chỉ bật cho phim này (`points.WORKFLOW_ONLY`); điểm Shots bị bỏ vì Board và Video thay nó.
- **Design**: `episode/design.tsx` xuất `DESIGN: Sheet[]` (kit `kit/design.tsx`, import `'../../engine/design'`). Stage bọc tập bằng `withDesign` và Root đăng ký `<Id>Design` (mỗi bảng một khung). `design.tsx` không thuộc helpers của shot và `kit/design.tsx` không thuộc `kit_files`, nên thêm hay sửa bảng không làm đổi hash shot, `reuse_key` hay kit hash. Dấu của bảng = mục + các khai báo nó với tới + kit hash + hash `kit/design.tsx` (`design.src_shas`). Duyệt theo nhóm `design@cast|sets|props`. Ảnh xám 1/12 ở `design/.approved/<nhóm>.json` (`filmcheck/picapprove.py`, dùng chung với Board theo phần) giữ duyệt khi mã đổi mà hình không đổi; bảng thêm sau khi duyệt là "new". `design suggest` (`designsuggest.py`): nhân vật = tên VIẾT HOA kiểu Look (cả bí danh `export const YOU = HERO`) mà shot tự viết hoặc helper của nó viết (một tầng); bối cảnh = component `…Set` (bản đêm khi shot nói night/dark); đạo cụ = component dùng ở 2 shot đến 60 % số shot, tối đa 24.
- **Video theo phần**: `remotion part <phim> <phần>` (`partvideo.render` → `fixer.render_part`) chỉ chạy khi Board của phần đã duyệt (FR-025). Dựng từng đoạn vào `out/parts/.work-<phần>/`, ghép, gắn tiếng cắt từ giọng và nhạc, giữ `<phần>.prev.mp4` và bản chỉ hình ở `out/parts/.video/`. Dấu = `board.rm_sigs` của các shot cùng `rendered_at`; video cũ hơn mã thì shot đó vào `stale_shots`. Ghi chú theo giây: `t` → shot (`shot_at`). Duyệt `video@<phần>` lưu khung giữa mỗi shot để giữ duyệt khi vẽ lại mà hình như cũ.
- **Master**: `remotion master <phim> --from-parts` (`fixer.master_from_parts`) nối bản chỉ hình của các phần theo thứ tự, kiểm tổng số khung, trộn tiếng như `render`, ghi bản ghi dựng `drawn: "parts"` (đặt `shot_hashes` hiện tại để `fix` sau đó chỉ vẽ shot đổi), rồi `mixcheck` + `master`.
- `remotion workflow on <phim> --from <phim nháp> --map Characters=cast,Sets=sets` (`designmove.py`): kiểm ảnh Board của phim nháp vẫn là ảnh đã duyệt, rồi so phần hình (bỏ dải nhãn 22 px, chỉ ảnh 1 khung) với bảng thứ n của nhóm. Nhóm khớp hết thì duyệt kèm `source: "carried from …"`, nhóm lệch thì chờ chủ xưởng.

## Nền Blender (specs/085)
- Bối cảnh: `films/<phim>/blender/sets/<tên>.py`, không `import`. `views(v)`: `v.view(tên, loc, look, lens, move=dict(loc, look, ease), focus, fstop, samples, over=1.15, shots=[…], alpha)`; góc có `move` phải có `shots`, dài bằng khoảng đồng hồ rộng nhất của các shot đó. `build(k, variant)`: `k` là `tools/blender/sets/diorama.py` (`mat brick box poly cyl tor ball soft lamp sky rng math exposure gamma saturation`). `VARIANTS = (…)` cho nhiều phòng một script. Số máy quay chỉ để trong `views()`, không thì mọi góc vẽ lại.
- `remotion plates` (`tools/blender/views.py`): khoá góc = mã script bỏ `views()` + số liệu góc + khung + tệp `tools/blender/sets/`; khoá ở `public/plates/index.json`, không vào mã duyệt. Sửa `diorama.py` hay `entry.py` làm **mọi** góc của mọi phim cũ đi. Chạy dở thì chạy lại, ảnh đã vẽ được giữ. Mã 0 / 1 script lỗi / 2 đầu vào sai / 3 không GPU, không Blender, hay ở trong việc của app.
- `episode/plates.ts` do lệnh ghi: mỗi góc một khai báo một dòng, nên `film.helpers` chỉ làm cũ đúng shot và bảng dùng góc đó. Tên ảnh có mã nội dung, giữ một bản trước.
- `kit/plate.tsx` nhập thẳng từ `'../../engine/plate'`, không qua `kit/index.ts`: phim không có nền giữ nguyên kit hash (`plates.uses`). `<Plate view t>` và `at(view, t, x, y, z)` dùng đồng hồ của shot, không `useCurrentFrame()`.
- Đường fframes: `svg/entry.tsx` ghi `href` của từng khung, `plates.py` kiểm từng ảnh (có, đọc được, đúng loại, trong phim, đúng mã) trước khi vẽ; ảnh hỏng thì dừng, nêu shot và ảnh. Ảnh không qua `<Plate>` cũng bị từ chối.
- Video ghép từ các phần: khung khoá không nằm ở mép phần của lượt vẽ mới, nên `fixer._splice_plan` chọn mép shot trùng khung khoá.
- `film push --code`: phim đang làm trong việc của app (thư mục `jobs/<việc>/films/`), chỉ code và ảnh. `templates.save` từ chối phim có nền.
- Test: `tests/remotion/test_plates.py`, `test_plates_fix.py`, `tests/blender/test_views.py` (Blender giả), `test_projection.py` (Blender thật, tự bỏ qua khi máy không có).

## Người phẳng trong bối cảnh 3D (specs/086)
- Tệp của phim: `episode/stage/cast.ts` (`CAST`), `episode/stage/S<n>.tsx` (mỗi shot một cảnh; được `import` cảnh khác hay `./lib`), `episode/stage/ledger.json` (thay đổi cố ý qua chỗ cắt, có `why`), `blender/sets/<nơi>.py`. `episode/plates.ts` và `public/plates/stage/` do lệnh ghi.
- Script bối cảnh không `import`; có `build(k, variant)`, `props(k, variant)` (mỗi đồ dựng ở gốc toạ độ) và bốn bảng chỉ gồm số và chữ: `PROPS` (`size`, `grips`; đồ trên đĩa hay khay: thêm `rim: [bán kính, độ cao]` của mép đĩa), `SURFACES` (`z`, `x`, `y`), `SPOTS`, `LIGHT`. Python đọc chúng bằng `ast`, không mở Blender.
- `kit/stage/`: `draw` `face` `arms` `cast` `scene` `acts` (hàm trả chuỗi SVG, chạy trong Node), `index.tsx` (`<Stage>`), `sheets.tsx` (bảng nhân vật cho bước Design). Đơn vị mét và giây, hàm chỉ theo `t`, không giờ máy, không ngẫu nhiên.
- Ba bước, chỉ cho phần đã đổi: Node tính mọi khung (`svg/stage.ts` → `scene.json`) và bộ kiểm đọc; fframes vẽ tấm nhân vật (`tools/fframes/layers.py`: vẽ trên nền đen và nền trắng để lấy độ trong); Blender EEVEE dựng tấm trong bối cảnh (`tools/blender/sets/stage.py`). Khung có dữ liệu như cũ thì giữ ảnh cũ (hard link), bản trước giữ một lượt.
- Khoá: `own` (code cảnh và tệp nó gọi, `cast.ts`), `set`, `kit`, `look`, `key` ở `public/plates/stage/index.json`. `key` là mã dữ liệu mọi khung và là tên thư mục ảnh, nên nháp và đủ khung cho cùng `plates.ts`, không mất duyệt. `render|fix|board|part` thiếu ảnh hay ảnh cũ thì dừng và nêu lệnh `stage` cần chạy.
- Vẽ nhanh hơn (specs/089):
  - `film.json → samples` 16 | 32 (vắng = 32, khoá `look` cũ giữ nguyên); `template-stage` ghi 16 và 25 fps.
  - Lớp người vẽ **cùng lúc** với Blender: `lane.py` bọc `stage.py`, chờ `scenes/<shot>/READY` của từng cảnh rồi mới đọc. Thiếu RAM hay chạy lại sau lỗi thì về tuần tự. Mỗi lượt ghi `out/stage/timing.json`; `cards_s` và `blender_s` chồng nhau.
  - Nhiều nơi vẽ chung một lượt (`_batches`, tới khoảng 700 khung): mỗi Blender mở một lần cho vài nơi, và người của nơi sau được vẽ khi nơi trước đang dựng. Hết việc của lượt này thì luồng vẽ người làm sẵn cho lượt sau (`then`, `_Cards._ahead`; chỉ ở chat, việc của app xin từng lượt); lỗi ở phần làm sẵn được bỏ qua và báo khi tới lượt. Đo 2026-12-29 trên "Bánh cô Ba" (2860 khung, 16 mẫu): 0,51 giây/khung. Ảnh của cảnh đã xong được đổi sang JPG ngay trong lúc vẽ, vào `out/stage/new/`, và chỉ vào phim khi cả lượt xong (`_Taker`). Ổ làm việc cần khoảng 4 MB mỗi khung của một lượt.
  - Không sửa `stage.py`, `entry.py`, `diorama.py`, `kit/stage/`: chúng nằm trong khoá, sửa là mọi cảnh cũ phải vẽ lại. `lane.py`, `probe.py` nằm ngoài khoá.
  - `setprobe.py` + `sets/probe.py`: tối đa 6 góc mỗi nơi và giờ, ảnh 320 px, tia để biết trời. Số đo giữ ở `out/stage/probe.json`, luật tính lại từ số đo nên đổi ngưỡng không phải vẽ lại. Trong nhà hay ngoài trời theo `LIGHT.kind` (`SUN` = ngoài trời). Ngưỡng đo trên "Bánh cô Ba" và bối cảnh cố ý làm hỏng; đổi ngưỡng thì chạy lại cả hai. Đêm tối cách 2 nấc (trung vị 54) vẫn cho qua.
  - `_pilot`: đủ khung ngoài phần đầu chờ `video@<phần đầu>` ở trạng thái `approved` (`partvideo.state`; sửa phần đầu sau khi duyệt thì phải duyệt lại). `left` ước tính phần còn lại, `video send` ghi vào `parts.json → draw`.
  - Design: `plates.undrawn` theo từng bảng; `plates.check` của `<Id>Design` chỉ xét nền các bảng sắp vẽ.
- `--check` chỉ tính và soi (vài giây), `--probe` chỉ soi bối cảnh, `--draft` chỉ vẽ khung Animatic và Board cần. Mã 0 / 1 cảnh lỗi / 2 đầu vào sai / 3 không GPU, không Blender hay không phải máy chủ xưởng / 4 thiếu fframes.
- Luật soi: `hand_off reach elbows floating sink card_cut order pop slide face_cut face_hidden edge_on speaker stiff` (`stagecheck.py`), `cut_hold cut_place cut_time cut_twice cut_heading cut_prop cut_180 cut_jump` (`stageledger.py`). Mỗi lỗi có cách sửa. Thêm luật thì thêm một cảnh sai và một cảnh đúng vào `tests/remotion/stagefaults.py`.
- Cố định trong máy (kim, cánh cửa, bánh xe): `PROPS` rồi đặt `fly: true`. Tay để trên bàn: `{ to: { world: [x, y, z] } }`. Đồ đang cầm chuyển động dọc tia nhìn. Tay tới và rời đồ qua `holdFrom`. Cầm cán, quai, đũa, miếng nhỏ: `kind: 'fist'` (cán: các ngón ôm quanh), `'pinch'` (miếng nhỏ) hoặc `'sticks'` (đũa dọc theo bàn tay; dùng tay phía gần, trước ngực, không để cổ tay gập ngược) kèm `split` (chỗ cầm của cán, quai để `front` âm: lòng tay ra sau đồ). Nhấc đồ từ bàn lên miệng: `{ from: { world }, to, k, lift: true }`, thiếu `lift` thì đồ khuất sau tay lúc nhấc. Tay buông là `'rest'`, không dùng `'fist'`. Khuỷu, cổ tay trễ, ngón đổi dáng do bộ dựng tự làm mượt cả cảnh (`glideElbow`, `prepare()`); cảnh chỉ nói tay đi đâu, lúc nào. Đồ trên đĩa cầm bằng `carry(…, 'plate', 'left', 'front')` hoặc `grasp`: ngón cái trên mép, các ngón đỡ dưới. Miệng của ai: `w.at(tên, 'mouth')`. Ăn thì bẻ một miếng rồi đưa lên miệng, không úp mặt vào đồ.
- Bước Camera đo máy từ chính cảnh; Design vẽ bảng từ `cast.ts`; `sound-suggest` đọc `events` và bước chân. Không dùng cùng `withCam`; phim có cảnh loại này chưa lưu thành template.
- Trong việc của app (có `STUDIO_JOB`, specs/087): `stageshots.make` tính và soi tại chỗ, ghi `out/.draw/scenes/<cảnh>/`, rồi `drawclient.draw` xin lõi từng nơi một; ảnh nằm ở chỗ làm việc của chủ xưởng `app/<việc>/<phim>/stage/`, việc chép về và `taken()`. Yêu cầu chỉ có tên cảnh, số khung, khoá; lõi tự đọc tệp của phim (không theo link), soi bối cảnh bằng `safeset`, chép bản đã soi rồi mới mở Blender. Không thêm trường nào chứa đường dẫn hay lệnh vào yêu cầu.
- Việc dừng, im 30 giây hay worker khởi động lại thì lõi tắt đúng Blender của việc đó. Chạy lại lệnh thì vẽ nối. Thời gian Blender vẽ không tính vào giới hạn một lượt của Claude (`Worker.run_limit_of`: 60 phút + 10 phút mỗi phút phim, trần 8 giờ; `STUDIO_RUN_LIMIT_S` đặt cứng).
- "Fix with Claude" chép ảnh và bối cảnh về phim (`worker.put_plates`) trước `episode/`.
- Test: `tests/online/test_draw_api.py`, `test_stage_app.py`, `tests/blender/test_safeset.py`, `test_gpulock.py`, và `test_stagekit.py`, `test_stagecheck.py`, `test_stageshots.py`, `test_setprobe.py`, `test_stage_old.py`, `test_stagegrammar.py`, `test_stageapp.py`.

## Đường dựng nhanh fframes (specs/082, 084)
- `film.json → "renderer": "fframes"` (vắng là `"remotion"`): việc video của phim (`render`, `fix`, `part`, `master --from-parts`) không qua Chrome. Node vẽ mỗi khung thành SVG (`svg/build.mjs` → `<rm>/.ffbundle/<khoá>/frames.cjs`, `svg/tosvg.mjs`, `svg/entry.tsx`), `studio-ff.exe` bên Windows vẽ trên GPU (`tools/fframes/`, `ffpath.py`), tiếng trộn bằng ffmpeg (`ffpath.sound`). Tiếng do code phim phát (`<Audio>` trong shot) vẫn qua Remotion. Máy không phải Windows + WSL: dựng bằng Remotion kèm một dòng thông báo.
- Mọi phần kiểm trước khi vẽ (`fframes status`): thiếu phần thì mã 4, không có GPU thì mã 3. Mỗi lúc một việc dựng nhanh (`<win_dir>\lock`), việc sau chờ tối đa 10 phút.
- Ảnh tĩnh (specs/084): mọi lệnh hỏi `engine.browser(doc)` (có phim) để lấy đúng bộ vẽ; `engine.browser()` không phim là Chrome, chỉ `ffcompare` và tiếng tự phát dùng. `ffpath.stills` gom một lô khung rời của một composition (`<Id>`, `<Id>Board`, `<Id>Design`, `<Id>Cam`, `<Id>CamEdge`) vào một lần chạy, ra PNG không mất dữ liệu; `ffpath.camdata` lấy `camera.json` từ Node. Đổi `svg/` thì gói Node tự dựng lại (hash của `svg/` nằm trong khoá). Bộ vẽ không nằm trong hash duyệt, nên đổi bộ vẽ không làm cũ Board hay Design đã duyệt.
- `build.json` ghi `path`, `gpu`, `stages` (svg, transfer, draw, sound). Video dựng bởi đường kia thì vẽ lại cả phim (`why_full: drawn by the other path`).
- Video của đường nhanh có khung khoá ở đầu mỗi phần (khoảng 300 khung), không ở mỗi shot: `fix` vẽ lại **cả phần** chứa shot rồi ghép ở mép phần, nên các khung ngoài phần được chép nguyên (SC-005). Nhiều việc video gộp trong một lần chạy `studio-ff`.
- `remotion ffcompare <phim> [--frames 30] [--at …]`: cùng khung, vẽ bằng Remotion (cỡ đầy đủ) và đường nhanh từ code hiện tại, SSIM từng khung, `out/ffcompare/report.json` và `sheet.jpg` (trái Remotion, phải fframes); dưới ngưỡng (min 0,97, trung vị 0,98) thì mã 1. `--bench A:B` dựng video A..B cả hai cách và in thời gian.
- Viết kit cho đường nhanh: chỉ `<div>` (nền, transform, opacity, blend, filter; đặt theo pixel thì thêm viền, bo góc, cắt; một dòng chữ có `font-size`) và SVG; `<img>`, chữ nhiều dòng, `foreignObject`, CSS lạ thì phần đó dừng và nêu tên shot.
- Mặc định (specs/083): `remotion new` ghi `renderer` cho mọi phim mới theo `film.default_renderer()` (→ `ff.default()`), `--renderer` thắng; `--renderer fframes` trên máy không dùng được thì mã 4, không tạo phim. Template không mang `renderer`. `remotion renderer <phim> [fframes|remotion]` = `film.set_renderer` (dùng chung với op `renderer-set`). `build.json → encoder` (`nvenc`; vắng trên video của đường nhanh = `x264`): khác bộ mã hoá hiện tại thì vẽ lại cả phim (`why_full: drawn by the other encoder`), vì ghép phần cần cùng thông số luồng.
- Vai phụ không tên lấy hạt giống từ thứ tự vẽ trong khung (`ActingFrame.seq`, đặt ở `withActing`), không từ `React.useId`: id của Chrome đếm mọi component đã mount trong tab, id của Node khác hẳn, nên hai đường cho cử động khác nhau (coin-flip: SSIM 0,84 → 0,993).
