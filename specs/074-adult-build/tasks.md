# Tasks: Dáng người lớn và kiểu áo (specs/074)

- [x] T001 Ghi dấu kit của mọi phim trong `films/` trước khi sửa (scratchpad `kit-before.json`)
- [x] T002 [US1] `tools/remotion/kit/build.tsx`: `buildParts`, `adult`, `elder`, `headAt`, vẽ áo len, cardigan, váy, tóc hói, vai rộng, thu đầu
- [x] T003 [US1] `tools/remotion/kit/rig.tsx`: chỉ chèn dòng `// build` / `{/* build */}` (trường Look, import, `bx`, bọc đầu, `torso`, `skirt`, `hair`)
- [x] T004 [US2] `tools/remotion/film.py`: `uses_build`, bỏ dòng build và `build.tsx` khi băm cho phim không dùng
- [x] T005 [US2] `tests/remotion/test_build.py`: dấu phim cũ không đổi, ảnh Hero look cũ trùng bản đã bỏ dòng, dáng người lớn đầu ≤ trẻ và `handR` không đổi
- [x] T006 [US1] `films/coin-flip-sheet`: MOM áo len và bảng MOM váy, GRANDPA người già cardigan hói, REX người lớn; vẽ lại Board, soi 15 mục, gửi duyệt trên app
- [x] T007 Tài liệu: `tools/remotion/CLAUDE.md` mục 074, skill `film-make` một dòng
- [x] T008 Chạy `tests/remotion`, `tests/run.sh`, `tests/filmcheck`; so tiêu chí SC-001..SC-004
