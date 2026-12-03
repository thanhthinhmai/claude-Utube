# Quickstart: 049

1. Test không mạng: `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh`.
2. Tập thử (tốn credit, chỉ khi người dùng đồng ý):
   - `sh bin/studio remotion new whatif-<đề> --whatif`; viết `episode.json` có `chapters` (10–20 chương, đủ 7 nhịp).
   - `sh bin/studio remotion wi whatif-<đề> voice` (in ước tính) → hỏi → `… voice --yes`.
   - `… wi … plan` → `qc plan` đạt luật nhịp dài.
   - Mỗi chương: `wi … stills --chapter Cxx`, `wi … board --chapter Cxx`, xem, `selfcheck … --pass Cxx` khi đạt.
   - `remotion render … --no-mix` → `remotion holds …` → `wi … motiongrid …`.
   - `wi … music --dry` → hỏi → `STUDIO_RM_PAID=1 … music` → `wi … sfx` → `wi … mixcheck`.
   - `remotion render …` (có tiếng + master) → báo cáo dài.
3. Kỳ vọng: 7–10 phút, đoạn mở ≥ 27 cắt/phút, phần sau ≥ 13, không shot > 12 s, −14 LUFS, `holds` mã 0.
