# Research: 051

## R1. Tệp số đo gốc theo chế độ

- **Decision**:
  - Mỗi chế độ có một tệp riêng: `frames-video.json` và `frames-still.json`.
  - Chế độ của một lượt là `mode` mà `remotion state` dự kiến: `video` khi video thô khớp code, `still` khi không khớp.
  - Lượt qc đọc tệp của chế độ dự kiến.
  - Sau khi vẽ, lượt qc chỉ ghi khi chế độ thực vẽ thuộc đúng chế độ dự kiến: `video` → video; `gpu`/`software` → still. Nếu khác thì không ghi, vì khoá gốc tính theo chế độ dự kiến sẽ sai.
  - Tệp của chế độ kia không bị đụng tới.
- **Rationale**: Khoá gốc của 050 đã gồm chế độ dự kiến và `frames_gen`. Tách tệp theo chế độ là đủ để hai chế độ không ghi đè nhau. Mọi điều kiện đo cả phim của 050 nằm sẵn trong khoá và trong phép so chế độ thực vẽ, nên giữ nguyên (FR-004).
- **Alternatives considered**:
  - Bỏ chế độ khỏi khoá. Không được: khung cắt từ video (đã mã hoá) và khung Remotion vẽ khác nhau từng điểm ảnh, nên số đo không chắc bằng nhau.
  - Không cho qc chạy khi video thô chưa khớp. Cách này đổi hành vi người dùng đang dùng; xem nhanh trước khi `fix` vẫn có ích.

## R2. Ảnh dùng chung phải đúng ảnh đã đo (FR-007)

- **Decision**: Mỗi khung (khung giữa và khung chuyển động) lưu thêm `sha` (SHA-256, 16 ký tự hex) của ảnh lúc ghi tệp số đo gốc. Khi đọc, mọi khung sẽ dùng lại phải có ảnh trên đĩa với `sha` trùng. Ảnh thiếu hoặc khác thì shot của nó vào tập đổi, nên được đo lại cùng hai shot kề bên.
- **Rationale**: Ảnh trong `.check/shots/` dùng chung cho hai chế độ, nên một lượt ở chế độ kia có thể đã vẽ đè. Băm ảnh JPEG nhỏ (960 px) rất nhanh.
- **Bổ sung sau đo thật**: Khung cắt từ video và khung Remotion vẽ khác nhau từng byte, nên sau một lượt still thì mọi ảnh đều khác `sha` và lượt video đo lại cả 240 shot. Vì vậy mỗi lượt ghi số đo gốc chép thêm ảnh vào `.check/shots/.mode-<kind>/`. Khi ảnh chung khác `sha` mà bản sao trùng thì chép bản sao về và dùng lại khung.
- **Alternatives considered**: Tách thư mục ảnh theo chế độ. Cách này phải đổi chỗ đọc ảnh của bảng ảnh, nhãn và trang app (`.check/shots/sheet-*.jpg`, Done so far), tức đổi nhiều hơn.

## R3. Tệp cũ của 050

- **Decision**: Nếu không có tệp của chế độ đang dùng mà có `frames.json` cũ có `mode` thuộc chế độ đó, đọc `frames.json`. Khung cũ không có `sha` thì được tin như ở 050. Sau lần ghi đầu tiên theo chế độ, xoá `frames.json`.
- **Rationale**: Theo FR-006, phim đang làm dở không bị mất một lượt qc tăng dần.

## R4. Nhãn không theo chế độ (FR-008, thêm sau đo thật)

- **Decision**: `labels.json` lưu thêm `label_base`, là khoá gốc của 050 bỏ chế độ và `frames_gen`. Nhãn của shot không đổi (mã shot trùng) được giữ khi `label_base` trùng, cả khi lượt đó đo cả phim vì chế độ chưa có số đo gốc (trừ `--full`).
- **Rationale**: Khoá của 050 có chế độ, nên sau một lượt still thì lượt video gán nhãn lại cả 240 shot (226 s, phần lớn là gọi Opus). Nhãn cỡ/góc của cùng một code giống nhau ở hai chế độ.
