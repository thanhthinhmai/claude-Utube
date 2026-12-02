# Research: 048 What If theo template

## R1. Dấu của shot cho tự soi
- **Decision**: dấu mỗi shot = băm của (mã shot trong `shots.tsx` theo `film.shot_hashes`) + (khung đầu, khung cuối của shot trong `timeline.json`) + băm chung của `parts.tsx` và `index.tsx`. Đổi `parts.tsx`/`index.tsx` làm cũ mọi shot; đổi kit không làm cũ (kit không sửa trong việc phim; đổi kit đi spec-kit).
- **Rationale**: đúng "khớp bản ảnh hiện tại" ở mức đủ chặt, không bắt soi lại cả phim khi chỉ sửa một shot.
- **Alternatives**: băm ảnh tĩnh PNG (ảnh đổi theo trình duyệt/GPU, dễ báo cũ giả); băm cả `film_hash` (đổi một shot làm cũ cả phim).

## R2. Nơi lưu
- **Decision**: `films/<phim>/selfcheck.json`.
- **Rationale**: `episode/*` nằm trong `FILM_FILES` → ghi vào đó làm đổi `film_hash` và làm `_from_raw`/fix nghĩ phim đã đổi.

## R3. Nhận phim What If
- **Decision**: `film.json` → `"method": "whatif"` (cùng khoá với phim AE của 045). `remotion new <phim> --whatif` ghi sẵn. Phim Remotion không có khoá này không bị chặn.

## R4. Chặn ở đâu
- **Decision**: `remotion render` (toàn phim: mọi shot), `remotion fix` (các shot nêu tên), `remotion wi <phim> master` (master.py dựng video → toàn phim). Không chặn `build`, `stills`, `board`, `motiongrid` (chúng là bước soi).
- **Mã thoát**: 1 (`check`), lời nêu shot + điểm + lệnh sửa.

## R5. Tự duyệt điểm
- **Decision**: không sửa `points.py`; skill ra lệnh `sh bin/studio point approve <phim> <điểm> --source chat --by claude-auto`. `film.json → "auto_review": false` tắt tự duyệt cho phim đó.
- **Rationale**: `source` bị giới hạn ui/chat/api trong module chung; `by` đủ để ghi "tự động" (FR-007).

## R6. Credit
- **Decision**: giữ cơ chế có sẵn: `wi voice` cần `--yes`; `wi sfx` chỉ gọi ElevenLabs khi `STUDIO_RM_PAID=1`. Skill bắt hỏi trước hai lệnh đó, kèm ước tính (`sfx --dry`, số ký tự kịch bản). Không thêm code.

## R7. Tài liệu tham chiếu
- **Decision**: chép nguyên 5 tệp vào `tools/remotion/refs/`; `README.md` ghi nguồn, MIT, và bảng đổi đường dẫn template → xưởng (`python <skill>/scripts/x.py <slug>` → `sh bin/studio remotion wi <phim> x`; `src/engine` → `tools/remotion/kit`; `src/episodes/<slug>` → `films/<phim>/episode`; `out/<slug>` → `films/<phim>/out`).
