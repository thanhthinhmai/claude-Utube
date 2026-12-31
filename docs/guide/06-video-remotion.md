# Video Remotion

Phim Remotion gồm những tệp nào, các lệnh dựng và sửa, cách dùng template, và 8 bước của một tập What If.

## Remotion là gì trong xưởng

Remotion vẽ phim bằng React: **mỗi shot là một component**, một hàm thuần theo thời gian `t`. Xưởng có bộ dựng chung ở `tools/remotion/kit/` (nhân vật, phòng, máy quay, hiệu ứng). Remotion chỉ lo hình; kịch bản, giọng, tiếng và gói đăng là các bước sẵn có của xưởng.

Cài một lần: `sh bin/studio deps remotion`.

## Tệp của một phim

```
films/<phim>/
  film.json            {"engine": "remotion", "slug", "fps", "method": "whatif", "template"}
  episode/
    episode.json       tiêu đề, kịch bản, chương, shot, âm thanh
    shots.tsx          mỗi shot một component (S1, S2, …)
    index.tsx          look chung: màu, chữ
    parts.tsx          phần vẽ riêng của phim (bối cảnh, đạo cụ)
    kinds.tsx          (tuỳ phim) máy quay Move, kiểu shot wide / cu / med
    inserts.tsx        (tuỳ phim) cảnh chèn: macro, sơ đồ, qua vai, góc thấp
    timeline.json      mốc đầu và cuối mỗi shot
    words.json         mốc thời gian từng từ của giọng đọc
  public/              voice.wav, music.wav, sfx.wav
  out/                 <slug>-raw.mp4, <slug>-final.mp4, ảnh storyboard, báo cáo
```

## Các lệnh chính

| Lệnh | Làm gì |
|---|---|
| `sh bin/studio remotion new <phim> --whatif` | Mở phim What If mới |
| `sh bin/studio remotion new <phim> --template <tên>` | Mở phim mới từ template |
| `sh bin/studio remotion build <phim>` | Kiểm kiểu và đóng gói code |
| `sh bin/studio remotion render <phim> --no-mix` | Bản nháp hình, không trộn tiếng |
| `sh bin/studio remotion render <phim>` | Bản cuối: dựng, trộn, chuẩn −14 LUFS |
| `sh bin/studio remotion fix <phim> S20,S25` | Chỉ dựng lại các shot đó rồi ghép theo khung |
| `sh bin/studio remotion selfcheck <phim>` | Bảng tự soi 11 điểm mỗi shot |
| `sh bin/studio remotion holds <phim>` | Tìm shot đứng yên quá 3 s |
| `sh bin/studio remotion wi <phim> <bước>` | Các bước What If: `voice`, `plan`, `stills`, `board`, `music`, `sfx`, `mixcheck`, `motiongrid` |
| `sh bin/studio remotion template save <phim> <tên>` | Lưu phim làm template |
| `sh bin/studio remotion acting <phim> --shots S1-S60` | Xem diễn xuất bằng chuyển động thật: video mẫu \| phim có tiếng, sách lật quanh mỗi hành động, số lần đổi miệng/mặt/tư thế mỗi giây so với mẫu |

**Dựng ít nhất có thể.** `render` tự giữ những shot không đổi và chỉ vẽ lại shot đã sửa. Khi kiểm bản nháp: gom mọi chỗ cần sửa vào **một** lần `fix`, rồi mới `render` bản cuối. Mỗi lần dựng lại cả tập 9 phút mất khoảng 30 phút trên GPU.

## Diễn xuất (acting v2)

Phim có dòng `withActing(…)` trong `episode/index.tsx` (phim mới của `remotion new` bật sẵn) thì nhân vật tự diễn mà không phải viết lại shot:
- miệng mấp máy theo lời (người nói lấy từ `episode.json → speak`; câu kể không đánh dấu thì nhân vật chính mấp máy, như video mẫu);
- chớp mắt, liếc mắt, lông mày nhướn ở từ nhấn, đổi nét mặt mượt qua 3 khung;
- thở, dồn trọng tâm, gật đầu khi nói; hành động có `who` trong `keys` thì có lấy đà, quá đà, lắng.

Kiểm bằng chuyển động thật, không chỉ ảnh tĩnh: sau bản nháp chạy `sh bin/studio remotion acting <phim> --shots <phần>`, xem `out/acting/sbs.mp4` và các ảnh sách lật, sửa shot bị đánh dấu rồi mới ra bản cuối. Xoá dòng `withActing` thì nhân vật vẽ y như trước.

## Template

Template là khuôn của một phim đã làm tốt: look (`index.tsx`), phần vẽ riêng (`parts.tsx`), máy quay và kiểu shot (`kinds.tsx`, `inserts.tsx`), giọng, khoảng nghỉ, bộ âm thanh, khung chương. Template không mang kịch bản, shot hay tiếng của phim cũ.

- Xem danh sách: `sh bin/studio remotion template list`, hoặc trang **My styles** của app.
- Mở phim từ template: nói với Claude "làm … theo template bunker-days", hoặc dùng `remotion new --template`.
- Lưu một phim làm template: `sh bin/studio remotion template save <phim> <tên>` (thêm `--force` để cập nhật).

## Máy quay 3D: dựng máy trước

Phim mở từ template đã chuyển sang máy 3D (như `bright-life`) có máy quay 3D bật sẵn, ở dòng `withCam(…)` trong `episode/index.tsx`. Phòng được quay bằng một máy đứng trong phòng, theo mét:
- vật gần trượt nhanh hơn vật xa, người to dần khi máy lại gần, chân luôn chạm sàn;
- người xoay theo góc máy (chính diện, 3/4, nghiêng, lưng), có bóng đổ trên sàn và mặt sáng, mặt tối theo đèn chính.

Thứ tự làm:
1. Đặt bối cảnh và người theo mét.
2. Vẽ đường máy cho cả cảnh: vài điểm khoá; mỗi shot là một đoạn trên đường đó.
3. Duyệt bằng bảng 4 ô (sơ đồ từ trên, bố cục 3D, phim, dòng thời gian).
4. Đặt diễn xuất.
5. Dựng.

| Lệnh | Làm gì |
|---|---|
| `sh bin/studio remotion camboard <phim>` | Bảng 4 ô, ra `out/camboard.mp4`; `--stills S1,S5` ra ảnh từng shot |
| `sh bin/studio remotion camcheck <phim>` | Bắt máy đi vào tường, viền trống, đi lùi giữa hai điểm khoá, giật, lượn quá 30° quanh người, phòng xoay quá giới hạn, người lật trước–sau quá một lần |

- Shot chỉ có khung 2D (nhìn vào một điểm, zoom) thì máy tự động biến khung đó thành một đường đi ngang, tiến nhẹ, êm. Cỡ đường đi tính theo độ sâu của phòng.
- `auto: false` tắt máy tự động. `volume: false` tắt khối và bóng. Xoá cả dòng `withCam` thì phim về máy 2D cũ, hình ra y hệt trước.
- Vì người là thẻ phẳng, máy chỉ lượn quanh một người tối đa khoảng 30° trong một shot. Cần góc khác thì cắt sang shot mới.

## Dựng theo một video mẫu

Muốn một phim có máy quay, nhịp, diễn xuất và tiếng giống một video đã học (bài [Học một kênh mới](04-hoc-kenh-moi.md)), xưởng có các lệnh sau. Chỉ học **cách làm**: câu chuyện, lời và nhân vật phải là của mình.

| Bước | Lệnh | Ra gì |
|---|---|---|
| Học lời của mẫu | `sh bin/studio learn captions <bộ mẫu>` rồi `learn lines <bộ mẫu>` | Câu và đánh dấu (`[music]`, `[crying]`…) của từng shot mẫu |
| Dựng máy theo mẫu | Ghi `follow` trong `episode.json` (shot nào theo shot mẫu nào), rồi `sh bin/studio remotion follow <phim> --write` | `episode/follow.tsx`: mỗi shot đẩy, kéo, trôi đúng như shot mẫu |
| So với mẫu | `remotion compare <phim>` · `remotion strip <phim> --shots S4` · `remotion sbs <phim>` | Bảng lệch, ảnh phim trên mẫu dưới, video mẫu cạnh phim |
| Neo diễn xuất vào lời | `remotion words <phim>`, khai `keys` trong `episode.json`, `qc plan <phim>` | Hành động chính rơi 0–4 khung sau từ của nó |
| Gợi ý tiếng | `remotion sound-suggest <phim>` | Loại tiếng và mật độ của mẫu theo bối cảnh, tiếng nào kho đã có |
| Lên app | `sh bin/studio film pull <phim>` rồi `film push <phim>` | Push từ chối khi app còn sửa chưa kéo về; giữ bản trước; kiểm md5 |

Đừng chép tay phim vào kho của app: các bản sửa "Fix with Claude" trên app sẽ mất. Luôn `film pull` trước `film push`.

## 8 bước của một tập What If

Tập What If đi theo template 8 bước. Tri thức nằm ở `tools/remotion/refs/` (công thức, look, kit, âm thanh, bẫy).

1. **Script**: chốt năng lực, luật, 3 màn demo tăng dần, một cú ngoặt có số liệu thật và nguồn. Mặc định 15–25 s, 45–65 từ; câu nào cũng phải là một hình nhìn thấy được.
2. **Voice**: ElevenLabs, **dừng hỏi credit** trước khi đọc. Sửa khoảng nghỉ rồi đọc lại phần đã cache thì miễn phí.
3. **Shot list**: thường 9–14 shot cho tập ngắn; đoạn mở ≥ 27 cắt mỗi phút, mỗi lần cắt đổi cỡ và góc. `qc plan` phải đạt.
4. **Storyboard**: viết `shots.tsx`, dựng ảnh khung chính (`wi stills`, `wi board`).
5. **Tự soi**: chấm thật thà từng shot theo 11 điểm (đọc được, cỡ, ánh sáng, nổi khối, chiều sâu, đầy khung, phối cảnh, diễn, liền mạch, chữ, của mình). Chưa đạt thì `render` từ chối.
6. **Animate**: chuyển động từ tư thế khoá, có lấy đà, giữ nhịp, quán tính. Máy quay êm: đẩy chậm tối đa khoảng 8–15 %, trôi nhẹ; chuyển động chính đến từ hành động trong khung, không từ máy rung.
6b. **Board: duyệt ảnh lật trước video**: mỗi shot một dải 5 khung (đầu → cuối shot), vẽ trên GPU trong vài phút cho 60 shot thay vì ~20 phút dựng video. Claude soi 15 mục (11 điểm trên và 4 điểm vật lý: người chạm mặt đỡ, đồ vật chỉ động khi có tay tác động, làm việc đúng cách thật, đồ đạc đúng chỗ) rồi gửi lên app ở mục **Board**. Bạn bấm lên dải ảnh để ghim ghi chú, bấm "Send notes to Claude": Claude sửa đúng các shot đó và vẽ lại ảnh lật, không dựng video. Duyệt xong thì mới `render`/`fix` được. Lệnh: `sh bin/studio board build <phim> [--chapter C01]`, `board status <phim>`.
   - **Phim dài làm từng đoạn: duyệt theo phần.** Board chia thành các phần (P1, P2… hoặc theo chương). Mỗi phần là một nhóm có trạng thái riêng (✓ đã duyệt, ↻ đổi sau khi duyệt, • chưa gửi) và một nút "Approve P1" riêng. Duyệt P1 xong là Claude dựng được video của P1, trong khi P2 vẫn đang vẽ. Sửa P2 không làm P1 phải duyệt lại. Xem bằng lệnh `sh bin/studio board parts <phim>`.
7. **Sound**: mỗi hành động thấy được một tiếng, có nền, có nhạc theo tâm trạng. **Dừng hỏi credit** trước khi tạo tiếng và nhạc.
8. **Master và giao**: −14 LUFS, đỉnh dưới −1 dBTP, `qc`, gói đăng, đưa lên app.

Tập dài hơn 60 giây là **một phim nhiều chương**. Bài [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md) đi qua từng bước với số liệu thật.

## Quy trình đầy đủ trên app (specs/076)

Phim Remotion bật quy trình đầy đủ thì đi hết các bước ngay trên trang việc của app, trong chính phim đó. Không cần dựng phim nháp riêng như `coin-flip-sheet`. Bước nào cũng có cùng một cách làm: xem, ghim ghi chú (dán được ảnh chụp bằng Ctrl+V), bấm "Send notes to Claude" hoặc duyệt. Bước sau chỉ mở khi bước trước đã duyệt.

1. **Script**, 2. **Voice**: như mọi phim.
3. **Design**: ba nhóm bảng mẫu. **Characters** là các nhân vật đứng cạnh nhau, có góc chính diện, ¾, nghiêng, sau lưng và các biểu cảm. **Sets** là mỗi bối cảnh một ảnh, có cả bản đêm nếu phim dùng. **Props** là các đạo cụ lặp lại. Mỗi nhóm có nút duyệt riêng. Bảng mẫu vẽ bằng chính mã mà các shot dùng, nên sửa một nhân vật ở đây thì cả phim đổi theo. Nhóm đã duyệt mà hình không đổi thì không phải duyệt lại.
4. **Animatic**: cả phim, mỗi shot một khung chính đứng yên đúng độ dài của shot, có giọng và nhạc tạm. Xem để bắt lỗi nhịp, shot quá dài hay quá ngắn. Bấm "Note at this moment" để ghi chú ngay giây đó.
5. **Camera**: theo cảnh, mỗi lần các cảnh của phần sắp dựng. Claude viết máy quay bằng lời ("máy giữ ngang mắt cả nhà rồi đẩy chậm vào mẹ khi mẹ giơ đồng xu"), xưởng đo máy thật của phim và viết bằng lời bên cạnh. Hai bên lệch thì nút duyệt bị khoá. Phim 2D có bảng bố cục 2D vẽ khung máy di chuyển; phim máy 3D có bảng máy 4 ô (đường máy nhìn từ trên, bố cục 3D, phim, độ cao theo thời gian). Cảnh đã duyệt được ghi vào sổ máy `camera-book/` để các phim sau học cách đặt máy.
6. **Actions**: mỗi động tác lặp lại (tung xu, ngồi xuống, đi, cầm đồ) là một ảnh lật 5 khung lấy từ một shot mẫu của chính phim. Duyệt một lần là duyệt cách làm động tác đó cho mọi shot có nó. Claude sửa cách làm thì động tác phải duyệt lại, và Board báo các shot dùng động tác chưa duyệt.

Bước 4–6 mở ở phim mở bằng New film → Remotion trên app (ô "Make it step by step on this page"), hoặc `sh bin/studio remotion workflow on <phim> --v2`. Phim đã bật quy trình trước đó vẫn ghi "soon" ở ba bước này.
7. **Board theo phần**: mặc định mỗi chương một phần, 45–90 giây, khoảng 30 shot. Chương dài hơn 2 phút thì tách ở chỗ đổi bối cảnh.
8. **Video theo phần**: mỗi phần dựng riêng một video có tiếng. Bạn xem, bấm "Note at this moment" để ghi chú ngay giây đó (app tự biết là shot nào), hoặc bật "Watch the previous version" để so với bản trước. Mỗi phần có nút duyệt riêng.
9. **Sound → Master → Publish**: master được ghép từ video các phần đã duyệt, khớp từng khung, không dựng lại hình.

Lệnh:

- Bật quy trình: `sh bin/studio remotion workflow on <phim>`. Lệnh này cũng đề xuất cách chia phần.
- Xem trạng thái: `sh bin/studio workflow status <phim>`.
- Bước Design: `sh bin/studio design suggest <phim> --write` (tự tìm nhân vật, bối cảnh, đạo cụ), `design build <phim>`, `design status <phim>`.
- Bước Animatic, Camera, Actions: `sh bin/studio remotion animatic build <phim>`, `remotion camera measure <phim> K01`, `remotion actions suggest|build <phim>`.
- Bước Video: `sh bin/studio remotion part <phim> <phần>` (chỉ chạy trên GPU), rồi `video status <phim>`.
- Ghép master: `sh bin/studio remotion master <phim> --from-parts`.
- Phim đã duyệt nhân vật và bối cảnh ở một phim nháp riêng thì thêm `--from <phim nháp> --map Characters=cast,Sets=sets` khi bật. Nhóm nào có hình khớp với phần đã duyệt thì được giữ duyệt; nhóm khác hình thì chờ bạn duyệt lại.
- Việc đang làm bằng chat muốn chuyển sang app (để worker của app trả lời "Send notes to Claude"): `sh bin/studio job adopt <mã việc>`. Lệnh in kế hoạch rồi dừng; chỉ làm thật khi thêm `--yes`, và chỉ khi chủ xưởng đồng ý.

## Agent duyệt thay bạn (specs/077)

Bạn không muốn tự duyệt từng bước thì bật agent duyệt. Có ba cách bật:

- tick ô "Let the reviewer agent approve the steps for me" ở New film → Remotion;
- tick ô "Let the reviewer agent approve steps for me" ở khung **Reviewer** trên trang việc;
- chạy `sh bin/studio reviewer on <phim> [--steps camera,actions,board,video]`.

Agent là một lượt Claude Opus riêng. Nó không phải Claude đang làm phim và không thấy lý lẽ của Claude đó. Mỗi khi một bước gửi duyệt, agent tự xem bằng chứng: ảnh, ảnh lật, khung trích từ video, số đo, lời máy quay. Rồi nó chấm theo bảng kiểm của bước đó (`tools/runner/checklists/`), chia ba nhóm: kỹ thuật, UI/UX, tay nghề làm video. Kết quả là một trong ba việc:

- **Đạt**: agent tự duyệt. Danh sách Reviews ghi "via the reviewer", kèm điểm từng mục.
- **Lỗi sửa được**: agent ghim ghi chú "Reviewer: …" lên đúng cảnh, shot hay phần rồi gửi Claude sửa. Agent gửi tối đa 2 vòng cho một bước. Lần thứ ba nó chuyển cho bạn.
- **Nghi, hoặc là chuyện khẩu vị** (nội dung, giọng, tiêu đề): bước vẫn chờ bạn. Khung Reviewer hiện câu hỏi của agent, các lựa chọn và lựa chọn agent đề xuất.

Agent **không bao giờ** tiêu credit ElevenLabs, miễn luật qc, trả lời câu hỏi Claude gửi bạn, hay merge. Agent không được nghe tiếng, nên âm thanh chỉ được chấm bằng số đo. Quyết định của bạn luôn thắng. Bạn duyệt trước thì kết quả của agent bị bỏ. Bấm "Undo reviewer approval" để huỷ lần duyệt của agent; bước đó quay về chờ bạn duyệt. Xem tình trạng bằng `sh bin/studio reviewer status <phim>`.

**Autopilot** (specs/078): bạn muốn phim tự chạy tới cuối mà không phải trả lời agent duyệt thì bật ô "Autopilot: decide the reviewer's questions for me" ở khung Reviewer, hoặc chạy `sh bin/studio reviewer autopilot on <phim>`.

- Agent duyệt hỏi mà mọi mục đã đạt và nó đề xuất duyệt: autopilot duyệt.
- Các trường hợp khác: autopilot gửi lại Claude kèm mục trượt, câu hỏi và lựa chọn agent đề xuất. Claude được dặn dựng lại các bước phía trước đã stale trước.
- Mỗi bước, autopilot quyết tối đa 3 lần kể từ lần duyệt gần nhất. Quá 3 lần thì bước đó chờ bạn.
- Autopilot không trả lời câu hỏi của Claude (credit ElevenLabs), không miễn luật qc và không thay phim trên app.

## Dựng nhanh bằng fframes (specs/082, 083, 084)

Trên máy Windows có GPU NVIDIA, xưởng vẽ video của phim Remotion mà không cần Chrome, nhanh khoảng 4–5 lần (phim 16 phút: khoảng 15 phút thay vì khoảng 1 giờ). Kịch bản, shot và kit giữ nguyên; chỉ bộ vẽ đổi.

Từ specs/084, các bước Design, Animatic, Camera, Actions, Board và ảnh kiểm của phim fframes cũng vẽ bằng fframes: 155 ảnh Board khoảng 4 giây, 37 bảng Design khoảng 7 giây. Ảnh bạn duyệt vì thế cùng bộ vẽ với video cuối. Hai phim cùng cần vẽ thì phim sau tự chờ phim trước (tối đa 10 phút).

**Mặc định cho phim mới (specs/083).** Phim Remotion mới (`remotion new`, cả `--whatif`, `--template`, và New film → Remotion trên app) tự dùng fframes khi máy dùng được, không thì dùng Remotion và in một dòng lý do:
```
renderer: fframes (gpu NVIDIA GeForce RTX 5060)
renderer: remotion (program: studio-ff.exe missing → install the Windows app …)
```
Phim cũ không đổi. Chọn khác khi tạo: `remotion new <phim> --renderer remotion` (hoặc ô "Who draws the video" trên form New film).

**Xem và đổi bộ dựng của một phim:**
```
sh bin/studio remotion renderer <phim>              # bộ dựng của phim, ai vẽ video gần nhất (GPU, bộ mã hoá, thời gian)
sh bin/studio remotion renderer <phim> remotion     # đổi; lần dựng sau vẽ lại cả video
```
Trên app: dòng "Renderer" ở bảng Video của trang việc, nút "Switch to …" (không dựng gì ngay).

**Cài đặt.** App desktop Windows mang sẵn studio-ff và FFmpeg giấy phép LGPL (mã hoá bằng NVENC của GPU NVIDIA): không cần cài gì thêm. Kiểm: `sh bin/studio fframes status` (dòng `program: bundled <bản>`, dòng cuối "new Remotion films use it").

Tự build (không bắt buộc, cho người phát triển): Rust (`winget install Rustlang.Rustup`), Visual Studio 2022 Build Tools (C++), LLVM (`winget install LLVM.LLVM`), FFmpeg 9.0.2 shared của BtbN, rồi
```
sh bin/studio fframes config --ffmpeg 'C:\đường\dẫn\ffmpeg-n9.0.2-…-shared-9.0'
sh bin/studio fframes build
sh bin/studio fframes fonts
sh bin/studio fframes status
```
Bản tự build ưu tiên hơn bản kèm app khi nó build từ cùng nguồn; muốn chỉ định hẳn một tệp: `fframes config --bin '<studio-ff.exe>'`.

Kiểm hình giống Remotion: `sh bin/studio remotion ffcompare <phim>` vẽ 30 khung cả hai cách, in SSIM từng khung và ghi `out/ffcompare/sheet.jpg` (trái Remotion, phải fframes).

Lưu ý:
- Máy không phải Windows, hay xưởng nhóm (máy chủ), thì phim dựng bằng Remotion.
- Một shot có thứ fframes không vẽ được (`<img>`, đoạn chữ HTML) thì việc dừng và nêu tên shot. Ảnh nền thì dùng nền Blender (mục dưới).
- `fix` trên đường nhanh vẽ lại cả phần (khoảng 10 giây phim) chứa shot sửa.
- Video dựng bằng bộ mã hoá cũ (x264, trước specs/083) được vẽ lại cả phim một lần.

## Nền 3D dựng bằng Blender (specs/085)

Phim Remotion có thể đặt nhân vật vẽ phẳng lên nền do Blender dựng từ code của chính phim. Nền đứng yên thì một ảnh, nền có máy quay chạy thì mỗi khung một ảnh. Cần Blender 5.2 trên máy và GPU (`sh bin/studio blender status`).

1. Viết bối cảnh ở `films/<phim>/blender/sets/<tên>.py`: `views(v)` khai các góc máy, `build(k, variant)` dựng cảnh (hộp, trụ, gạch, đèn, trời).
2. Dựng ảnh nền:
```
sh bin/studio remotion plates <phim> --status       # góc máy nào mới, cũ, thiếu khung
sh bin/studio remotion plates <phim>                # chỉ vẽ góc máy đã đổi
sh bin/studio remotion plates <phim> street/door    # một góc
```
3. Trong shot: `import { Plate, at } from '../../engine/plate'; import * as P from './plates';` rồi `<Plate view={P.street_door} t={t}>…</Plate>`. `at(P.street_door, t, x, y)` cho biết điểm (x, y) mét của bối cảnh nằm ở đâu trên hình và một mét dài mấy điểm ảnh, để đặt chân nhân vật đúng chỗ.

Lúc nào làm: nền đứng yên dựng trước bước Design. Nền có máy chạy dài đúng bằng shot, nên dựng sau khi Animatic đã chốt độ dài; thu lại giọng thì chạy lại `--status`.

Phim đang làm trên app thì Claude trong việc của app tự dựng nền, bạn không phải làm gì (specs/087). Muốn dựng từ chat thì `film pull <phim>`, `remotion plates <phim>`, rồi `film push <phim> --code`.

Lưu ý:
- Nền chưa dùng chung được với máy quay 3D `withCam`. Phim có nền chưa lưu thành template được.
- Thiếu một ảnh nền thì việc dựng dừng và nêu tên ảnh, không ra khung trống.

## Người vẽ phẳng đi lại trong bối cảnh 3D (specs/086)

Nhân vật vẽ phẳng đứng thật trong phòng, trong phố 3D: có bóng, đi sau bàn, cầm đồ, ngồi, ôm nhau. Cần Blender 5.2, đường dựng nhanh fframes và GPU NVIDIA trên máy Windows của chủ xưởng.

**Làm trên app (specs/087):**
1. Cài Blender từ blender.org. Vào **Settings** › **Blender (3D scenes)** xem đã "Ready" chưa. App không tìm thấy thì điền đường dẫn `blender.exe`, bấm **Save**, rồi **Test**.
2. **New film** › Remotion › tick **Flat characters in 3D sets**. Ô mờ là máy chưa dùng được; lý do ghi ngay bên dưới.
3. Duyệt từng bước như phim khác: Script, Voice, Design, Animatic, Camera, Actions, Board, Video, Sound. Claude viết cảnh, tự soi lỗi, rồi xin app dựng bằng Blender. Trang việc hiện "Drawing 3D scenes: 3 of 12 done", cảnh đang vẽ và thời gian còn lại.
4. Ghim ghi chú vào shot rồi "Send notes to Claude": chỉ cảnh đã đổi được dựng lại. Đổi một căn phòng hay một nhân vật dùng chung thì mọi cảnh có nó phải dựng lại; Claude ghi số cảnh vào nhật ký việc.

Mỗi lúc chỉ một phim dùng card đồ hoạ. Phim khác chờ tới lượt và trang việc nói đang chờ. Dừng việc giữa chừng thì Blender tắt theo; chạy tiếp thì dựng nối từ ảnh đã có. Thiếu Blender, card bận hay hết chỗ trống thì việc nêu lý do và cách sửa, không ra khung trống.

**Làm từ chat** ("làm phim người phẳng trong bối cảnh 3D về…"), hoặc `sh bin/studio remotion new <phim> --look stage` để có phim mẫu hai cảnh:

```
sh bin/studio remotion stage <phim> --check       # chỉ tính và soi lỗi, vài giây
sh bin/studio remotion stage <phim> --draft       # vài khung mỗi cảnh, để xem trước
sh bin/studio remotion stage <phim> --probe       # chỉ soi bối cảnh, khoảng 10–15 giây mỗi nơi
sh bin/studio remotion stage <phim>               # đủ khung, khoảng 0,5 giây mỗi khung, phim 8 phút khoảng 2 giờ
sh bin/studio remotion stage <phim> S12           # một cảnh vừa sửa
sh bin/studio remotion stage <phim> --status      # cảnh nào mới, cũ, thiếu
```

- Phim mới dùng bộ nhân vật mới: ngón tay cử động riêng, thân xoay theo hướng đi, mỗi người một dáng, kiểu áo, tóc và cách để tay. Muốn đổi thì ghi chú ở bước Design, ví dụ "cho anh lao công đội mũ xanh, áo có vạch phản quang". Phim cũ giữ nguyên hình.
- Lệnh soi báo tay rời đồ, đồ lơ lửng, người nhảy dáng, mặt bị cắt, và sai lệch giữa hai cảnh liền nhau. Mỗi lỗi kèm cách sửa.
- Trước khi vẽ, xưởng tự soi từng bối cảnh qua góc máy của chính các cảnh: trời lộ trên đầu tường, quá tối, cháy sáng thì dừng và nêu nơi, cảnh, cách sửa; mảng tường trống lớn thì nhắc. Ảnh soi ở `out/stage/probe/`. Cố ý để tối thì chủ xưởng miễn: `sh bin/studio qc except <phim> <nơi> set_dark --reason "…"`.
- **Duyệt phần đầu trước**: phim quy trình đầy đủ dài hơn 90 giây, có từ hai phần, chỉ được vẽ đủ khung phần đầu (60–90 giây). Duyệt Video phần đó xong thì phần còn lại mới được vẽ; sửa phần đầu sau khi duyệt thì phải duyệt lại trước khi vẽ thêm. Lúc gửi duyệt, khung Video ghi tốc độ vẽ thật và số giờ còn lại. Bản nháp không phải chờ.
- **Design không chờ vẽ cảnh**: bảng nhân vật và đồ vật vẽ được ngay sau Voice. Bảng bối cảnh chỉ cần một cảnh nháp của nơi đó; bảng nào thiếu thì chỉ bảng đó bị để lại.
- Phim mới chạy 25 khung mỗi giây, 16 mẫu ánh sáng (`film.json → "samples": 16`). Phim cũ không có dòng này giữ 32 mẫu và giữ nguyên ảnh đã vẽ. Thời gian từng lượt vẽ ghi ở `out/stage/timing.json`.
- Trên app, một lượt chạy của Claude được 60 phút cộng 10 phút cho mỗi phút phim, tối đa 8 giờ; giờ chờ Blender không tính. Hết giờ thì ảnh đã vẽ vẫn còn, bấm Resume là làm tiếp.
- Đủ khung rồi thì `remotion render <phim>` như phim khác. Sửa một cảnh: `remotion stage <phim> S12`, rồi `remotion fix <phim> S12`.
- Phim đang làm trên app mà muốn dựng từ chat: `film pull`, dựng, rồi `film push <phim> --code`.
- Chưa dùng chung được với máy quay 3D `withCam`, chưa lưu thành template được.

## Đọc tiếp

- [Làm một video](05-lam-mot-video.md)
- [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md)
