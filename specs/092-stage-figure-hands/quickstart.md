# Quickstart

1. `sh bin/studio remotion stage films/thu-tay --check` → 0 lỗi.
2. `sh bin/studio remotion stage films/thu-tay` → mọi khung vẽ trên GPU; `out/stage/timing.json` ghi thời gian.
3. Dựng video, ghép cạnh mẫu, xem từng khung ở các đoạn đổi dáng tay (SC-002, SC-003).
4. `sh tests/remotion/run.sh` → đạt; mốc SVG của "Bánh cô Ba" không đổi (SC-005).

## Kết quả (2027-01-01)
- SC-001: chủ xưởng nói "Ổn" ở vòng 3. Hai vòng đầu bị từ chối vì dáng tay lúc đi: ngực nhìn thẳng trong lúc chân và đầu đi ngang.
- SC-002, SC-003: `tests/remotion/test_stage2.py`, và phép soi `fingers` trên mọi cảnh.
- SC-004: một agent ngoài ghép đúng cả hai bóng. Ghi nhận: nhìn riêng bóng thì mũ bảo hộ gần như đầu trọc, chỉ lộ mép vành.
- SC-005: 49 cảnh "Bánh cô Ba" có mã dữ liệu mọi khung giống hệt; `F.hashes`, `kit_hashes`, `stage_sheets` giống bản chính. Khoá `kit` trong sổ cảnh có đổi vì `stagebuild.mjs` nằm trong đó: lần `stage` kế tiếp tính lại vài giây và giữ nguyên ảnh.
- SC-006: phim mẫu đủ khung, 135 khung, hai lượt mỗi bộ: cũ 0,54 và 0,54, mới 0,53 và 0,55 giây mỗi khung.
- Còn yếu: bàn tay cận chưa có nếp da và bóng mềm; một vai ít đổi nét mặt.
