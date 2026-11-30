# Quickstart: kiểm chứng 043

## Không cần AE/Blender
1. `sh tests/filmcheck/run.sh` — `test_blocking.py` (chiếu, phía, góc, cỡ), `test_angles.py` (phim tổng hợp có 4 lỗi cài sẵn → báo 4/4, phim sạch → 0; gate; miễn bị từ chối trong việc; suggest ra chuỗi 0 lỗi chặn), `test_anglemap.py` (ảnh sơ đồ có đúng kích thước, có điểm ảnh màu đường 180°).
2. `sh tests/learn/run.sh` — `test_grammar.py`.
3. `sh bin/studio learn grammar whatif-long --write bright-suburb` → `step_share` khớp camera-042 §3 trong ±2 điểm (SC-005).

## Phim demo (SC-002, SC-003, SC-007)
1. `films/angles-demo/`: phim AE, phong cách bright-suburb, rig ball@3, bối cảnh `kitchen`, hai nhân vật, ~25 s, 8–10 shot (mở rộng, hội thoại, một người hành động, shot cuối kéo ra).
2. `angles map angles-demo` → xem `angles/map-A.png`.
3. `angles suggest angles-demo` → `angles choose angles-demo --all-star` → `angles plates angles-demo --chosen` (Blender GPU).
4. `qc angles angles-demo` → 0 lỗi chặn; `grammar_*` trong khoảng SC-003.
5. `angles place`, viết jsx, `camera suggest` → `ae build`/`ae render` theo skill film-make (giai đoạn thử: bỏ qua điểm duyệt).
6. `angles board angles-demo` → storyboard; xem video và khung dày qua mọi chỗ cắt.

## App (US4)
`sh tests/ui/run.sh`; mở trang Camera của việc phim demo → nút Storyboard.
