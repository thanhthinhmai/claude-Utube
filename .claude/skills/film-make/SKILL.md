---
name: film-make
description: Làm một bộ phim, video, clip của xưởng claude-Utube (theo phong cách thư viện lemo-opuscar hoặc phong cách riêng trong my-styles/), kể cả phim thuộc kênh, chọn đề cho kênh, kịch bản được chấm, giọng, kiểm theo tầng, dựng hình, gói đăng, và sửa theo ghi chú phim. Dùng khi người dùng nói "làm phim…", "làm video…", "làm clip…", "phim cho kênh…", "tìm đề cho kênh…", "làm gói đăng cho…", "Sửa theo ghi chú phim…". Không tạo spec cho từng phim.
---

# Luồng làm phim

Bạn đang ở dự án claude-Utube. Luật chung (hiến pháp, mức quy trình) nằm ở `CLAUDE.md` gốc; skill này là luồng làm phim đầy đủ. Agent của việc online và app dùng `tools/runner/JOB.md`, không dùng skill này.

## Đọc thêm theo loại phim
**Trước khi bắt đầu hoặc sửa một phim**, xem `films/<tên>/film.json` (phim mới: theo yêu cầu) rồi đọc **trọn** mọi tệp khớp. Một phim có thể khớp nhiều dòng. Mục được nhắc tên mà không có ở tệp này thì nằm ở các tệp dưới.

| Phim | Đọc |
|---|---|
| `engine: "remotion"` | [remotion.md](remotion.md) |
| … `method: "whatif"`, phim What If, hoặc phim nhiều chương | thêm [what-if.md](what-if.md) |
| … bám theo một video mẫu, hoặc template có `WORKFLOW.md` theo cách đó | thêm [follow-reference.md](follow-reference.md) |
| … người phẳng trong bối cảnh 3D (`--look stage`, có `episode/stage/`) | thêm [stage.md](stage.md) |
| … `workflow: "full"`, làm và duyệt trên app, agent duyệt, autopilot | thêm [app-workflow.md](app-workflow.md) |
| `engine: "ae"`, kể cả shot Blender | [after-effects.md](after-effects.md) |
| `engine: "page"` hoặc không có `film.json` | [page-film.md](page-film.md) |
| Thuộc một kênh, tìm đề, ghi bài học | [channels.md](channels.md) |

## Luồng chung
1. Chạy `sh bin/studio status`. Nếu chưa sẵn sàng thì chạy `sh bin/studio setup` và báo người dùng công cụ còn thiếu (xưởng không tự cài phần mềm hệ thống).
2. Đọc `lib/lemo-opuscar/AGENTS.md` và làm theo, **ở chế độ skill** của thư viện, với các điểm thay thế sau:
   - `LIB` = đường dẫn tuyệt đối tới `lib/lemo-opuscar`. Chạy công cụ thư viện từ `$LIB`; `build.sh` ghi `LIB=<đường dẫn>` ở đầu, không dùng `../..`.
   - Thư mục phim = `films/<tên>/` của dự án (chữ thường, số, gạch nối). Nội dung `films/` không vào git.
   - Phong cách riêng: đọc danh mục `my-styles/README.md` và lưu vào `my-styles/<slug>/`, **thay cho** `~/lemo-my-styles/`. Với phong cách riêng, đọc `DEMO.md` và `demo/` của nó (nếu có) trước phong cách gốc; nếu có `shots.json` thì lập bảng cảnh theo các tỉ lệ cỡ cảnh, góc máy, đổi cỡ giữa hai cảnh liền nhau và giữ chủ thể nét (specs/021).
   - Bộ dựng của phong cách, bộ dựng SVG, người thật, template và tay nghề đo được: [page-film.md](page-film.md).
   - Cài gói của thư viện bằng `sh bin/studio deps [voice] [music]`, **không** chạy thẳng `setup.sh` của thư viện (nó sẽ tải một bản thư viện khác vào `~/lemo-opuscar`).
   - **Dựng hình** (specs/019): ghi video bằng `sh bin/studio render <tên> --fps <rate của phong cách>` (bọc trong `job run … --step "Render"`), **không** gọi thẳng `video.mjs`; lệnh chỉ chạy khi các tầng kiểm ở bước 3b đã đạt; ảnh tĩnh, xuất sự kiện, kiểm thời gian đọc chữ bằng `sh bin/studio page still|events|readcheck <tên> …`. Xưởng tự dùng GPU nếu máy được (`sh bin/studio status` có dòng `dựng hình`), chia phim thành đoạn 10 giây, bị ngắt thì chạy lại để làm tiếp. Trên Linux/WSL2 có GPU, Chrome mở một cửa sổ ngoài màn hình: đừng tắt nó. Thiếu Chromium đầy đủ: `sh bin/studio deps gpu`; tắt GPU: `sh bin/studio config render software`.
2a, 2b. **Kênh, người nói, bài học, chọn đề**: [channels.md](channels.md). Phim thuộc kênh thì chạy `channel attach` ngay khi có tên phim.
3. **Kịch bản được chấm** (specs/010, phim có lời đọc), xen vào quy trình của thư viện:
   - Sau bước Brief: ghi `films/<tên>/BRIEF.md` (tóm tắt yêu cầu, tối đa 2000 ký tự).
   - Sau `TREATMENT.md`, trước giọng đọc: viết `SCRIPT.md` và `SOURCES.md` theo `specs/010-script-review-qc/contracts/files.md`. Tìm số liệu bằng WebSearch (tối đa 10 lượt, ưu tiên nguồn gốc: báo cáo, bài nghiên cứu, trang chính thức); mở mọi đường dẫn được dẫn bằng `sh bin/studio web fetch <url> --film <tên>`.
   - `sh bin/studio script check <tên>` tới khi đạt, rồi `sh bin/studio script review <tên>`. Mã 1: chỉ sửa các đoạn bị ghi P1 hoặc P2, rồi chạy lại. Mã 3 (hết 2 vòng sửa): dừng, báo người dùng điểm cuối và các lỗi còn lại.
   - **Điểm duyệt** (specs/026): mỗi phim có điểm duyệt bật theo kênh (mặc định Script và Shots; xem `sh bin/studio point status <tên>`). Ở mỗi điểm đang bật:
     - Có giao diện: `sh bin/studio review request <mã> --kind <script|voice|shots|mix|publish> --film <tên> --summary <tệp>`, báo người dùng đường dẫn, rồi `review wait`. Người dùng sửa và duyệt trên trang việc; trang chỉ chạy `sh bin/studio edit …`, không ghi tệp.
     - Không có giao diện: hỏi người dùng trong chat; đồng ý thì `sh bin/studio point approve <tên> <điểm> --source chat`.
     - Bị gửi lại (`revise`): sửa theo ghi chú rồi gửi lại yêu cầu của cùng điểm. Sau khi duyệt: `point status <tên>`, làm lại các bước "stale" theo thứ tự (kịch bản đổi thì dựng lại `lines.json` từ kịch bản rồi `voice make --changed`); điểm đang bật mà "stale" thì gửi lại yêu cầu duyệt khi tới nó.
     - Điểm Script: sau `script review` đạt, trước giọng. `voice make` từ chối khi kịch bản chưa được duyệt (`--skip-review "<lý do>"` chỉ cho bản thử, được ghi lại).
   - Phim không có lời đọc: `sh bin/studio script skip <tên> --reason "no narration"`.
   - Lời của `lines.json` lấy đúng từ kịch bản đã đạt (`qc` kiểm); xong giọng thì ghi `narration.json` có `lines_file`.
3b. **Kiểm theo tầng** (specs/020, mọi phim; lỗi nào cũng kèm mã cảnh hoặc mã dòng, thời điểm và cách sửa):
   - **Trang phim** xuất `window.SHOTS` (`[[t0, t1, set, mã cảnh]]`, nối liền từ 0 tới `DUR`), nên có `window.CARDS` (`[[t0, t1, id, chữ]]`) và `window.CUES` hoặc `cues.json`, và tôn trọng `window.CLEAN` (không vẽ phụ đề, thẻ chữ). Xem `specs/020-qc-before-render/contracts/film-page.md`.
   - **Tạo giọng** bằng `sh bin/studio voice make <tên>` (gọi `tts.py` của thư viện; dòng nào bị đọc sai thì thêm `"say"` với cách viết đọc đúng, chữ của kịch bản giữ nguyên; specs/023). Câu có giọng ElevenLabs (`el:<id>`, specs/036) tốn ký tự: lệnh in ước tính và dừng khi chưa có `--yes` — báo số ký tự cho người dùng và chỉ thêm `--yes` khi họ đồng ý; hết ký tự (mã 3) thì hỏi có đọc cả phim bằng `--provider kokoro` không. Cảm xúc chỉ được diễn với `ELEVENLABS_MODEL=eleven_v3`; với giọng khác trang Voice ghi "not applied with this voice" (thì thầm/hét chỉ được chỉnh âm lượng nhẹ). Đổi `fx`/`pitch` rồi `voice make --changed` không đọc lại câu (dùng `voices/.raw/`).
   - **Tầng 0, ngay sau khi tạo giọng:** lấy mốc từ bằng `sh bin/studio voice asr <tên>` (mô hình chung trong `tools/asr.json`, **không** gọi thẳng `asr_check.py`), rồi `sh bin/studio qc voice <tên>`. Khoảng nghỉ trong dòng hay lời lệch: làm lại đúng dòng đó. Cảnh báo `mispronounced` (từ nghe thành từ khác): thêm `say` rồi `voice make` lại.
   - **Điểm Voice** (specs/026, bật theo kênh): sau tầng 0 đạt, gửi `review request … --kind voice --film <tên>`. Người dùng nghe, sửa `say`, làm lại từng dòng (`voice make --only <dòng>`, `voice asr --only <dòng>`) hoặc đổi giọng, tốc độ cả phim trên trang.
   - **Điểm Mix** (specs/026, bật theo kênh): sau khi trộn (`kit/sound/mix.py`, đọc `mix.json` nếu có), gửi `review request … --kind mix --film <tên>`. Đổi nhạc hay mức tiếng chỉ trộn lại và ghép tiếng lại (`mux.sh`), không dựng lại hình.
   - **Tầng 1, trước khi vẽ:** `sh bin/studio qc plan <tên>` (vài giây): cắt giữa câu hoặc sát lúc câu dứt, cảnh chứa câu cuối của đoạn < 2,5 s, lặng > 20%, đuôi > 1,5 s, cảnh ngoài 1,1–6 s, phụ đề, thẻ chữ. Sửa kế hoạch rồi chạy lại tới khi đạt.
   - **Tầng 2:** `sh bin/studio qc shots <tên>`: mỗi cảnh một ảnh, khung phẳng, quá tối, cháy, **khung mờ** (không ô nào nét), chữ thiếu phông, chữ đè phụ đề; một lượt Claude độc lập gán cỡ cảnh và góc máy rồi so với `shots.json` của phong cách (specs/021); xem bảng ảnh `.check/shots/sheet-*.jpg` bằng mắt. Phong cách có `template.json` thì tầng này còn chặn `still_person` (cảnh có người, máy đứng, không gì cử động, từ 2 s; đo trên 4 khung không phụ đề, không đám đông) và cảnh báo `style_depth`. Cảnh cố ý phẳng hoặc tối: `sh bin/studio qc except <tên> <mã cảnh> <luật> --reason "…"` (từng cảnh, không miễn cả phim). Lệch số đo phong cách chỉ là cảnh báo: sửa, hoặc hỏi người dùng rồi ghi `sh bin/studio qc accept-style <tên> --reason "…"`.
   - **Điểm Shots** (specs/026, mặc định bật): sau khi tầng 1–2 đạt và trước `render`, gửi `review request … --kind shots --film <tên>`. `render` từ chối khi bảng cảnh chưa được duyệt. Phim dùng bộ dựng nên giữ bảng cảnh trong `scenes.json` (`{custom: [...], scenes: [...]}`, trang gọi `film({cues, custom})`) để người dùng đổi bối cảnh, máy, động tác trên trang; phim viết `SCENES` trong trang thì khung Shots chỉ xem.
   - **Tầng 3:** `render` tự kiểm từng đoạn (khung đen, hình đứng yên) và dừng ở đoạn lỗi; sửa cảnh rồi chạy lại, các đoạn trước được giữ. `--no-stop` ghi hết rồi báo; `--fresh` ghi lại tất cả. `--skip-checks "<lý do>"` chỉ dùng cho bản thử, và được ghi lại.
   - **Tầng 4, ở bước Self-check:** `sh bin/studio qc <tên>` (cùng luật nhịp với tầng 1, thêm âm lượng, dải âm lượng so với phong cách, độ khớp tiếng–hình, hình đứng im, ký tự thiếu phông; với `template.json`: máy đứng, motion720, thời lượng người đứng yên, chuyển cảnh). Sửa một vòng theo lỗi nó báo; còn lỗi thì báo người dùng một dòng khi giao, kèm các cảnh báo phong cách đã chấp nhận.
3a. **Gói đăng** (specs/011, mọi phim), sau Self-check:
   - Gói đăng dùng phụ đề đã đạt tầng 1 của phim; thumbnail được chụp không có phụ đề và thẻ chữ của phim.
   - Viết `films/<tên>/publish/pack.json` theo `specs/011-publish-pack/contracts/files.md`: 3 tiêu đề (tò mò, con số hoặc lợi ích, câu hỏi), mỗi tiêu đề có một thumbnail (thời điểm lấy từ bảng ảnh Self-check, chữ trên ảnh bổ sung chứ không lặp tiêu đề), 2 dòng mở đầu, tóm tắt, chương, 3–5 hashtag. Viết bằng ngôn ngữ của phim; số chỉ lấy từ `SCRIPT.md` hoặc `SOURCES.md`; không nêu tên kênh nào.
   - **Điểm Publish** (specs/026, bật theo kênh): sau `publish` lần đầu, gửi `review request … --kind publish --film <tên>`; người dùng chọn tiêu đề (`chosen` trong `pack.json`), sửa mô tả và hashtag trên trang.
   - `sh bin/studio publish <tên>`. Mã 1: sửa `pack.json` một lần rồi chạy lại; còn lỗi thì báo người dùng một dòng khi giao. Gói đăng không chặn việc giao phim.
   - Phim cũ đã xong (kể cả trước 010): người dùng nhờ "làm gói đăng cho <tên>" thì làm đúng hai bước trên, không dựng lại phim.
3c. **Sửa theo ghi chú phim** (specs/029), khi người dùng nhắn "Sửa theo ghi chú phim <tên>" (câu copy từ ô "Fix with Claude" của trang phim):
   - `sh bin/studio notes show <tên>` (dòng đầu `film: <thư mục>`: bản trong kho của app khi app đang chạy; dòng cuối `base: …`). Mở ảnh đính kèm theo đường dẫn được in.
   - **Liệt kê lại cho người dùng trước khi sửa**: từng ghi chú mở với số shot, mốc giây và nội dung, để người dùng thấy đọc đúng.
   - Sửa đúng các shot đó, dựng lại (phim web: `render`, trộn tiếng, `qc` ghi `shots.json`; phim After Effects: ghép lại bản tổng, ghi `shots.json` cạnh video), rồi `sh bin/studio film replace <tên> <video mới> [--shots <shots.json>]` (giữ đúng một bản trước cho nút "Watch the previous version").
   - Mỗi ghi chú sửa được: `sh bin/studio notes reply <tên> <mã ghi chú> "<đã đổi gì>" --done --base <base>`. Ghi chú chưa sửa được: `notes reply` không `--done`, kèm lý do. Không bỏ qua ghi chú nào. Mã 4 (sổ đã đổi): chạy `notes show` lại lấy `base` mới.
   - Phim web cũ chưa có `shots.json`: `sh bin/studio shots export <tên>` (đọc `SHOTS` của trang, không dựng lại).
4. Không sửa file nào trong `lib/` (hiến pháp VI). Muốn dùng phiên bản thư viện mới thì đổi `library.lock` theo quy trình spec-kit.
5. **Ghi việc lên giao diện** (`specs/003-studio-ui/contracts/skill-integration.md`):
   - Khi đã có tên phim: `sh bin/studio job start --kind film --name <tên> --film <tên>`; lưu dòng đầu (mã việc) vào `films/<tên>/.job`; in dòng `URL: …` cho người dùng ("Theo dõi trên giao diện: <URL>").
   - Đầu mỗi giai đoạn: `sh bin/studio job step <mã> "<giai đoạn>"`, ghi đúng một trong các tên tiếng Anh: `Treatment`, `Script`, `Look`, `Storyboard`, `Voice`, `Music`, `Picture`, `Mix`, `Render`, `Self-check`, `Publish`.
   - Lệnh dài (render, mux, tạo giọng): bọc bằng `sh bin/studio job run <mã> --step "<giai đoạn>" -- <lệnh…>` (cùng danh sách tên trên).
   - Xong: `sh bin/studio job done <mã> --film <tên>`; lỗi không tự sửa được: `sh bin/studio job fail <mã> "<lỗi>"`.
   - Storyboard (nếu người dùng yêu cầu) vẫn duyệt trong khung chat.
   - Điểm duyệt (specs/026): `review request <mã> --kind script|voice|shots|mix|publish --film <tên>` rồi `review wait`; trang việc có thanh tiến trình, khung sửa từng bước và cột "If you change this". Trang chỉ chạy `sh bin/studio edit <tên> <thao tác> … --base <dấu>` (mã 0 đạt · 1 lưu, kiểm chưa đạt · 2 không hợp lệ, không ghi · 4 nội dung đã đổi · 5 đang bận). `job start --points script,shots` đặt điểm duyệt riêng cho phim.
   - `job start` báo chưa cài giao diện (mã 1): bỏ qua các lệnh `job`, làm phim như cũ, gợi ý một lần `sh bin/studio deps ui`.

## Lệnh của xưởng
- `bin/studio`: `setup` · `status [--json]` · `kit use <phim> [--style S] [--update]` · `people list|new|sheet|approve|use|check` · `render <phim> [--skip-checks R] [--no-stop] [--fresh]` · `voice asr|make <phim>` · `qc voice|plan|shots|final <phim>` · `qc except|accept-style <phim> …` · `page still|events|readcheck|clip <phim>` · `deps gpu` · `config render auto|software` · `deps [voice] [music]` · `deps learn [--extra]` · `learn <lệnh>` · `deps ui` · `ui [open|status|stop]` · `job …` · `review …` · `deps online` · `admin create <email>` · `online up|down|logs|admin <email>` · `script check|review|status|skip <phim>` · `web fetch <url>` · `app start|status|stop|import` · `qc <phim>` · `publish <phim>` · `shots export <phim>` · `notes show|reply <phim> …` · `cast check|status|approve|use|library|notes show|notes reply <phim>` · `ae sheet <phim> [--only id,id]` · `ae rigs [--check|--lock id]` (specs/034) · `remotion new|build|render|fix|uses|status|wi <phim>` (specs/044) · `film replace <phim> <video> [--shots F]` (ghi chú từng shot trên trang phim, specs/029: `tools/filmcheck/shotnotes.py`, `shotsexport.py`) · `channel …` · `lesson …` · `topics …` · `config youtube-key` · `config model [<id>]` (một model Claude cho mọi lượt gọi, danh sách ở `tools/models.json`, specs/024); test: `sh tests/run.sh`, `sh tests/render/run.sh`, `sh tests/learn/run.sh`, `sh tests/ui/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/online/run.sh`, `sh tests/license/run.sh` (bài chạy thật, tốn tiền: `sh tests/online/live.sh`)
