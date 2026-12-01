# Implementation Plan: Bối cảnh Blender kiểu Việt

**Branch**: `047-vn-sets` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md) | **Mức**: Nhẹ

## Summary
Thêm 9 tệp bối cảnh vào `tools/blender/kit/sets/` theo đúng khuôn của `classroom.py`, `kitchen.py`: `build(k, light, seed)`, chỉ dùng `kit.mesh`, `kit.toon`, `kit.light`, `math`, `random`. Thêm tham số `flag` cho `office.build`. Không đổi API của bộ dựng, không thêm phụ thuộc.

## Technical Context
- Python 3 + bpy (Blender 5.2.5), dựng trên GPU (EEVEE), vật liệu toon của `kit/toon.py`.
- Kiểm: `tests/blender/test_sets.py` (đọc mã, không cần Blender), `blender build … --still`, `blender check` (worldcheck).
- Hệ trục: sàn z = 0, máy rộng nhìn theo `cam_dir`, `look` là tâm khung.

## Constitution Check
- VII: hình do code của xưởng sinh ra, Blender dựng trên GPU. Không dùng AI tạo ảnh. ✅
- VI: không sửa `lib/`. ✅
- V: mỗi bối cảnh một tệp, cùng khuôn với các bối cảnh cũ. Không thêm tầng trừu tượng. ✅
- Bản quyền: bối cảnh tự vẽ, không lấy hình của ai. ✅

## Thiết kế
| Bối cảnh | Kích thước | Đồ chính | Chỗ ngồi |
|---|---|---|---|
| canteen | 12 × 14 m | quầy cơm, khay inox, nồi, bàn dài, ghế băng, quạt trần, bảng thực đơn, cửa sổ ra sân | ghế băng |
| classroom_vn | 10 × 13 m | bảng xanh, bục giảng, bàn dài 2 chỗ, quạt trần, cửa sổ chấn song, khẩu hiệu, tủ sách | bàn |
| hallway_vn | dài 20 m | lan can, cột, cửa lớp, cây bàng ngoài sân, chậu cây | — |
| bedroom | 4.5 × 5 m | giường, gối, bàn học, đèn bàn, tủ, cửa sổ, kệ, tranh | — |
| dental | 5 × 6 m | ghế nha, đèn nha, khay dụng cụ, tủ, bồn rửa, áp phích răng | — |
| bus | 2.5 × 10 m | hai dãy ghế, lối đi, cửa sổ, vô lăng, tay vịn | ghế |
| park | ngoài trời | thảm picnic, giỏ, cây, ghế đá, đèn đường, lối đi, hồ | thảm |
| tvstudio | 14 × 16 m | sân khấu, màn LED, khán đài, đèn giàn, máy quay | khán đài |
| village_school | 8 × 9 m | mái tôn, tường gạch quét vôi, bảng đen, bàn gỗ dài, cửa sổ, cây ngoài | bàn |

Màu theo bright-suburb, tránh mảng lớn màu vàng `#f2c230` (chỉ áo nhân vật chính màu vàng).
