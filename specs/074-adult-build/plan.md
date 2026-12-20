# Implementation Plan: Dáng người lớn và kiểu áo (specs/074)

**Branch**: `074-adult-build` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md) | **Mức**: Nhẹ

## Summary
Thêm vào rig Remotion dáng người lớn và người già (đầu nhỏ lại quanh cổ, vai rộng hơn), ba kiểu áo mới (áo len, cardigan, váy) và kiểu tóc hói. Phần vẽ mới nằm ở tệp riêng `kit/build.tsx`. `rig.tsx` chỉ được **chèn** dòng có đuôi `// build` (mã TS) hoặc `{/* build */}` (trong JSX). Phim không dùng tuỳ chọn mới tính dấu kit với `rig.tsx` đã bỏ các dòng đó và không tính `build.tsx`, giống cách của specs/072. Thử bằng bảng mẫu `films/coin-flip-sheet` trên Board của app.

## Technical Context
- TypeScript/React SVG (`tools/remotion/kit/rig.tsx`, `Hero`) và Python (`tools/remotion/film.py`: `kit_files`, `_kit_bytes`).
- Test: `tests/remotion/` (unittest; probe Node vẽ SVG tĩnh như `test_acting.py`).
- Ràng buộc: phim cũ giữ dấu và vẽ trùng từng điểm ảnh; `LEG_LEN`, `joints`, `handR/handL` không đổi.

## Constitution Check
- VI (không sửa `lib/`): không đụng. VII (bộ máy Remotion): chỉ sửa kit chung, theo cách chèn dòng đã dùng ở 072. IX: đây là phần mềm của xưởng, đi spec-kit mức Nhẹ. Đạt.

## Thiết kế
1. **Trường của Look** (một dòng chèn `// build`): `build?: 'kid'|'adult'|'elder'`, `top?: 'hoodie'|'sweater'|'cardigan'|'dress'`, `bald?: boolean`, `shirt?: string` (màu áo trong của cardigan).
2. **`kit/build.tsx`**:
   - `buildParts(pose, look, j, kw)` trả `null` khi look không dùng tuỳ chọn mới. Khi có dùng, trả các mảnh:
     - `headT`: thu đầu quanh cổ (0, −114) với hệ số 0,78 cho người lớn, 0,8 cho người già; người già thêm đầu đưa ra trước;
     - `torso`: phần trên của thân (vai rộng ±52, cổ áo len, cardigan mở có cúc, thân váy);
     - `skirt`: váy, đi theo hai đầu gối nên vẫn đúng khi ngồi hoặc bước;
     - `hair`: tóc hói, hai bên và sau gáy.
   - Hàm tiện cho phim: `adult(look, top?)`, `elder(look, top?)`. Hai hàm này bỏ dây mũ khi `top` không phải hoodie.
   - Hàm `headAt(pose, look)`: tâm đầu đúng theo dáng.
3. **Chèn vào `Hero`**:
   - Một dòng TS tính `bx`.
   - Một lớp `<g transform={bx?.headT ?? ''}>` bọc nội dung nhóm đầu: dòng mở và dòng đóng, mỗi dòng có `{/* build */}`.
   - `{bx?.torso}` sau `{torso}`, `{bx?.skirt}` ngay sau đó, `{bx?.hair}` trước dòng Face.
   - Không có tuỳ chọn mới thì mọi mảnh là `null` hoặc phép biến đổi rỗng, nên ảnh trùng từng điểm.
4. **Dấu kit** (`film.py`):
   - `uses_build(doc)`: phim import `'../../engine/build'`, hoặc phim ghi `build:`, `top:` hay `bald:` trong `episode/*.ts(x)`.
   - Phim không dùng: bỏ dòng `// build` hay `{/* build */}` khỏi `rig.tsx` và bỏ `build.tsx` khi băm.
   - Dấu của phim có acting được tính bằng cùng hàm, với cả hai cách bỏ dòng.
5. **Bảng mẫu**: `coin-flip-sheet` dùng `adult`/`elder` cho MOM (áo len), GRANDPA (cardigan, hói), REX (giữ vest). Thêm một bảng MOM mặc váy. Vẽ lại Board, Claude soi lại 15 mục, gửi lên app.

## Kiểm tra
- **Test dấu**: mọi phim trong `films/` giữ `kit_hash` như trước khi sửa. Ghi dấu trước khi sửa.
- **Test ảnh**: vẽ SVG tĩnh của Hero với look cũ, so với bản `rig.tsx` đã bỏ dòng `// build` (cách của `test_acting.py`).
- **Test dáng**: với dáng người lớn, bán kính đầu × hệ số ≤ đầu trẻ, và `handR` không đổi.
- Chạy các bộ test: `tests/remotion`, `tests/run.sh`, `tests/filmcheck`.
