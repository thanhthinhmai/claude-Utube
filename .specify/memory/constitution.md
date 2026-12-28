# Hiến pháp dự án claude-Utube

claude-Utube là một **xưởng phim cho Claude**. Xưởng có hai việc: học phong cách hình ảnh và âm thanh từ các kênh YouTube, và làm phim bằng code theo phong cách đó hoặc theo các phong cách có sẵn trong thư viện.

Các lệnh `/speckit-plan`, `/speckit-analyze` và `/speckit-converge` đều kiểm tra theo file này. Vi phạm một nguyên tắc **PHẢI** được coi là lỗi nghiêm trọng nhất.

## Nguyên tắc cốt lõi

### I. Spec là nguồn sự thật
- Mọi tính năng **PHẢI** bắt đầu từ `spec.md` (cái gì và vì sao). Không viết code khi chưa có spec đã duyệt.
- Spec **KHÔNG ĐƯỢC** nhắc công nghệ. Công nghệ chỉ nằm trong `plan.md`.
- Khi yêu cầu thay đổi: sửa spec trước, rồi mới sửa plan, tasks và code.
- Ngoại lệ duy nhất là thay đổi ở **mức Trực tiếp** theo định nghĩa trong `CLAUDE.md`. Những thay đổi này vẫn **PHẢI** được kiểm chứng (nguyên tắc IV).

### II. Không đoán
- Mọi chỗ mơ hồ **PHẢI** được đánh dấu `[NEEDS CLARIFICATION: câu hỏi]` và hỏi người dùng.
- Không tự thêm tính năng "có thể cần sau này" (YAGNI).

### III. MVP trước, chia theo user story
- User story được xếp ưu tiên P1, P2, P3. P1 **PHẢI** tự chạy được và tự test được.
- Làm xong và kiểm chứng xong một story rồi mới chuyển sang story tiếp theo.

### IV. Đo được, kiểm chứng được
- Mỗi tiêu chí thành công **PHẢI** đo được bằng số liệu. Không dùng các từ như "đẹp" hay "giống".
- Logic quan trọng **PHẢI** có test tự động. Với hình, âm thanh và phim, **PHẢI** có thêm kiểm tra bằng số liệu (khung hình, màu, độ lớn âm thanh, thời gian) và xem thử thật.
- Không được báo "xong" khi chưa chạy kiểm chứng. Kết quả kiểm chứng ghi rõ: đạt, đạt một phần, hoặc thất bại. Bước nào không chạy được trong môi trường hiện tại thì **PHẢI** nói rõ.

### V. Đơn giản
- Bắt đầu với cấu trúc tối thiểu, dùng công cụ trực tiếp, không bọc thêm lớp trừu tượng khi chưa cần.
- Mọi độ phức tạp vượt mức **PHẢI** được giải thích trong mục "Complexity Tracking" của `plan.md`.

### VI. Thư viện gốc được giữ nguyên
- Thư viện phong cách bên ngoài (lemo-opuscar) **PHẢI** được giữ nguyên để cập nhật được từ bản gốc. Không sửa file bên trong nó.
- Mọi phần mở rộng (phong cách riêng, công cụ, skill) nằm **bên ngoài** thư viện, trong thư mục của dự án.

### VII. Ba bộ máy dựng hình, trộn theo shot cho phim nhân vật
- Xưởng có **ba** bộ máy dựng hình chính thức:
  - **Trang web dựng bằng code** (bộ máy đầu tiên, specs/019): giữ cho các phim và phong cách đang dùng nó. Bộ máy này có hai dạng, cùng là code React/HTML của xưởng, vẽ trên GPU:
    - **Trang phim** (`engine: "page"`): trang HTML của thư viện và bộ dựng của phong cách.
    - **Remotion** (`engine: "remotion"`, từ 2026-12-01, specs/044): bộ dựng chung ở `tools/remotion/kit/`, mỗi shot một component, sửa và dựng lại được từng shot theo khung. Video của phim Remotion được vẽ bằng Chrome, hoặc (từ 2026-12-24, specs/082) bằng **fframes** khi `film.json` ghi `"renderer": "fframes"`: cùng code React đó dựng thành SVG không cần trình duyệt, fframes vẽ trên GPU. Đây không phải bộ máy thứ tư (cùng code, cùng phim, cùng lệnh). Từ 2026-12-24 (specs/083), phim Remotion mới mặc định dùng fframes khi máy dùng được (Windows + WSL, GPU NVIDIA), không thì Remotion kèm lý do; phim cũ giữ nguyên, người dùng đổi được theo phim. Từ 2026-12-25 (specs/084), **mọi hình** của phim fframes (video, ảnh tĩnh, Design, Animatic, bảng máy và dữ liệu máy quay, Actions, Board) vẽ bằng fframes, không mở Chrome; chỉ tiếng do code phim phát vẫn qua Remotion. fframes (MIT) dùng ở bản ghim, không sửa; app Windows mang sẵn bản build cùng FFmpeg giấy phép LGPL (mã hoá NVENC, không phần GPL), người dùng vẫn tự build được.
  - **Adobe After Effects** (từ 2026-11-23): dự án AE do script ExtendScript của xưởng sinh ra, dựng bằng hàng đợi render của chính AE (AE để mở giữa các lượt). Đây là hướng chính cho cận, biểu cảm, thoại và đồ hoạ chữ của phim hoạt hình nhân vật.
  - **Blender** (từ 2026-11-26, specs/038): bối cảnh 3D do script Python của xưởng sinh ra, dựng trên GPU. Dùng cho cảnh rộng có không gian, máy đi hay vòng quanh, đám đông, ánh sáng và bóng đổ.
- Phim hoạt hình nhân vật (`engine: "ae"`) được trộn After Effects và Blender **theo từng shot**; mỗi shot ghi bộ máy của nó. Phim trang web (cả hai dạng) chỉ dùng một bộ máy, không trộn; phim Remotion **KHÔNG** có shot After Effects. Riêng phim Remotion (từ 2026-12-25, specs/085) được dùng **ảnh nền** do Blender dựng từ code của phim; nhân vật, chữ và đồ vật cử động vẫn do code của phim vẽ. Từ 2026-12-26 (specs/086), phim Remotion được có **cảnh sân khấu**: Blender dựng trọn khung hình từ code của phim, trong đó nhân vật là hình phẳng do code của phim vẽ (fframes) và đứng trong bối cảnh như tấm bìa; chữ và đồ hoạ vẫn do code của phim vẽ đè. Phim Remotion **KHÔNG** có nhân vật 3D.
- Nhân vật của phim trộn có **một** bản code (rig AE đã duyệt ở Cast); shot Blender dùng lớp nhân vật do chính rig đó xuất.
- Mọi hình của mọi bộ máy **PHẢI** do code của xưởng hoặc do Claude Code viết sinh ra. **KHÔNG ĐƯỢC** dùng mô hình AI tạo ảnh hay video.
- After Effects là phần mềm thương mại của người dùng; Blender là phần mềm miễn phí người dùng tự cài. Xưởng **KHÔNG ĐƯỢC** cài, tải, đóng gói, phân phối, bẻ khoá hay mua thay. Remotion là gói npm ghim bản 4.x, xưởng được đóng gói nó theo Remotion License (miễn phí cho cá nhân và tổ chức ≤ 3 người; xưởng là bản nội bộ); xưởng **KHÔNG ĐƯỢC** mua, cấp hay giả lập giấy phép Remotion thay ai, và lên bản có điều khoản mới phải đi spec-kit. Thiếu bộ máy nào thì báo rõ, không âm thầm đổi shot sang bộ máy khác.
- Thêm bộ máy thứ tư chỉ khi có lý do ghi trong "Complexity Tracking" và được người dùng duyệt.

### VIII. Học phong cách bằng đo, không bằng cảm nhận
- Học phong cách từ kênh YouTube theo phương pháp của claude-animated-shorts: xem đủ mọi khung hình, đo bằng công cụ, rút ra luật kèm con số. Chỉ lấy **phương pháp** và **style bible**, không lấy code dựng hình của repo đó.
- Kết luận nào cũng **PHẢI** có số đo hoặc khung hình làm bằng chứng. Kết luận nào sai khi kiểm tra lại thì **PHẢI** được sửa.
- Phong cách học được **PHẢI** lưu theo định dạng phong cách của thư viện (khung 11 mục), để dùng giống như phong cách có sẵn.

### IX. Spec-kit cho phần mềm, không cho từng phim
- Quy trình spec-kit dùng để xây xưởng: skill, công cụ, cấu trúc.
- Mỗi bộ phim đi theo quy trình làm phim của thư viện (brief → treatment → dựng → kiểm tra), **không** tạo spec cho từng phim.

## Bản quyền và nội dung

- Video tải từ kênh tham chiếu chỉ để học nội bộ: **không** đăng lại, **không** gửi đi, **không** commit vào repo.
- Ở dịch vụ online cho khách (giai đoạn 2), xưởng được tải video từ kênh YouTube khách nêu, **chỉ** để học phong cách, với các điều kiện:
  - Khách **PHẢI** xác nhận trước khi tải rằng họ có quyền dùng video, hoặc chỉ dùng để nghiên cứu phong cách.
  - Video nằm riêng trên máy chủ: **không** hiện, **không** phát, **không** cho tải về, **không** chia sẻ cho ai, kể cả chính khách.
  - Video **PHẢI** bị xoá khi học xong (đạt, dừng hoặc lỗi). Chỉ giữ số đo và vài khung hình làm bằng chứng cho bản phong cách.
  - Chủ xưởng chịu rủi ro pháp lý (điều khoản YouTube, bản quyền). Nên hỏi luật sư trước khi mở cho công chúng.
- Phim làm ra chỉ học **phong cách**. Câu chuyện, nhân vật, giọng đọc và nhạc **PHẢI** là của mình. Không nêu tên kênh tham chiếu trong phim.
- Tài sản bên thứ ba (font, hình, nhạc, mô hình, dữ liệu) chỉ dùng loại có giấy phép rõ ràng (CC0, CC BY, OFL, MIT) và **PHẢI** ghi vào `CREDITS`. Phần mềm có giấy phép riêng được nêu tên trong hiến pháp (Remotion, nguyên tắc VII) cũng ghi vào `CREDITS` cùng điều khoản.
- Không commit secret, API key hay file media nặng vào repo.

## Phần mềm hệ thống

- Xưởng, khi phát triển và khi chạy bằng lệnh, **KHÔNG ĐƯỢC** tự cài phần mềm hệ thống (gói của hệ điều hành, trình điều khiển, tính năng của Windows hay macOS). Thiếu thì báo người dùng thứ còn thiếu và cách cài.
- Ngoại lệ duy nhất là **app desktop** (specs/015 trở đi): app được bật một tính năng của hệ điều hành mà nó cần (ví dụ WSL2 trên Windows) **chỉ khi** người dùng tự bấm nút yêu cầu trong app **và** đồng ý quyền quản trị trong hộp hỏi của hệ điều hành. Trước khi bấm, app **PHẢI** nói rõ sẽ bật gì và có cần khởi động lại máy không. App không bật gì khi chưa có hai bước đồng ý đó.

## Quy trình làm việc

1. Chọn mức quy trình theo `CLAUDE.md`:
   - **Trực tiếp:** sửa rồi kiểm chứng.
   - **Nhẹ:** `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
   - **Đầy đủ:** `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → `/speckit-converge`.
2. Người dùng duyệt kết quả sau mỗi bước rồi mới chạy bước tiếp theo.
3. Mỗi tính năng nằm trên nhánh riêng `NNN-ten-tinh-nang` và thư mục riêng `specs/NNN-ten-tinh-nang/`.
4. Commit sau mỗi giai đoạn trong `tasks.md` hoàn thành.

## Quản trị

- Hiến pháp này có hiệu lực cao hơn mọi hướng dẫn khác trong dự án.
- Muốn sửa hiến pháp thì phải ghi lý do, được người dùng duyệt và tăng số phiên bản.

**Version**: 4.6.0 | **Ratified**: 2026-11-05 | **Last Amended**: 2026-12-26

### Lịch sử sửa đổi
- 4.6.0: Nguyên tắc VII: phim Remotion được có cảnh sân khấu do Blender dựng trọn, nhân vật vẫn là hình phẳng do code của phim vẽ (vẫn ba bộ máy, dựng trên GPU). Người dùng duyệt ngày 2026-12-26 (specs/086, sau đoạn thử "Hũ dưa" chấm mù 8,03 so với mẫu 8,13).
- 4.5.0: Nguyên tắc VII: phim Remotion được dùng ảnh nền do Blender dựng từ code của phim (chỉ ảnh nền, vẫn ba bộ máy, dựng trên GPU). Người dùng duyệt ngày 2026-12-25 (specs/085, sau demo 30 giây nhân vật phẳng trong bối cảnh 3D).
- 4.4.0: Nguyên tắc VII: mọi hình của phim fframes (không chỉ video) vẽ bằng fframes; Remotion còn vẽ cho phim và máy không dùng fframes, để so sánh, và cho tiếng do code phim phát. Người dùng duyệt ngày 2026-12-25 (specs/084, sau bài đo ảnh Board 42×, Design 6×, bảng máy 13×).
- 4.3.0: Nguyên tắc VII: phim Remotion mới mặc định dựng bằng fframes khi máy dùng được; app Windows mang sẵn studio-ff và FFmpeg LGPL (NVENC), không còn bắt người dùng tự cài bộ công cụ build. Người dùng duyệt ngày 2026-12-24 (specs/083, sau bài thử coin-flip 5,3×, firefly-path 4,9×, ifn-full 3,6×; chọn NVENC).
- 4.2.0: Nguyên tắc VII: video phim Remotion được vẽ bằng Chrome hoặc bằng fframes (chọn theo phim trong `film.json`), vẫn ba bộ máy; fframes ghim bản, không sửa, bộ công cụ build do người dùng tự cài. Người dùng duyệt ngày 2026-12-24 (specs/082, sau bài đo coin-flip: 26 s so với 110 s).
- 4.1.0: Nguyên tắc VII: Remotion là dạng thứ hai của bộ máy "trang web dựng bằng code" (vẫn ba bộ máy), phim Remotion không trộn AE; xưởng được đóng gói Remotion 4.x theo Remotion License (bản nội bộ), không mua hay giả lập giấy phép thay ai. Mục bản quyền cho phép phần mềm có giấy phép riêng được nêu tên trong hiến pháp. Người dùng chọn "cách A" ngày 2026-12-01 (specs/044).
- 4.0.0: Đổi nguyên tắc VII thành "Ba bộ máy dựng hình, trộn theo shot cho phim nhân vật": thêm Blender (người dùng tự cài, dựng trên GPU); phim hoạt hình nhân vật trộn After Effects và Blender theo từng shot, một bản code nhân vật; mọi hình bằng code, không AI tạo ảnh; sửa chữ `aerender` thành hàng đợi render của AE. Người dùng chọn "Trộn theo cảnh" ngày 2026-11-26 (specs/038).
- 3.0.0: Đổi nguyên tắc VII từ "Một bộ máy dựng hình" thành "Hai bộ máy dựng hình, mỗi phim một bộ": thêm Adobe After Effects làm bộ máy chính thức thứ hai (phần mềm thương mại của người dùng, xưởng không cài hay mua thay), mỗi phim dùng đúng một bộ máy.
- 2.2.0: Thêm mục "Phần mềm hệ thống": xưởng không tự cài phần mềm hệ thống; ngoại lệ cho app desktop bật tính năng của hệ điều hành (WSL2) khi người dùng bấm và đồng ý quyền quản trị.
- 2.1.0: Cho phép dịch vụ online tải video từ kênh YouTube khách nêu để học phong cách, kèm điều kiện (xác nhận quyền, giữ kín, xoá sau khi học).
- 2.0.0: Hiến pháp riêng cho claude-Utube. Thêm nguyên tắc VI–IX và mục bản quyền, nội dung.
- 1.1.0: Thêm 3 mức quy trình (Trực tiếp, Nhẹ, Đầy đủ) để tiết kiệm token.
- 1.0.0: Hiến pháp chung ban đầu.
