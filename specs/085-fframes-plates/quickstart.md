# Quickstart: thử tính năng

1. `sh bin/studio remotion new thu-nen --renderer fframes`, viết `films/thu-nen/blender/sets/street.py` theo mẫu trong contracts.
2. `sh bin/studio remotion plates thu-nen` → ảnh trong `public/plates/`, `episode/plates.ts`. Chạy lại: báo không có gì đổi.
3. Trong shot: `import * as P from './plates'`, `<Plate view={P.street_wide} t={t}>` và đặt nhân vật bằng `at(…)`.
4. `sh bin/studio board build thu-nen`, `sh bin/studio remotion render thu-nen` → nền hiện ở cả hai.
5. Đổi một góc máy, chạy `plates` rồi `remotion fix thu-nen S02` → chỉ đoạn vẽ có S02 được dựng.
6. Xoá một ảnh rồi `render` → dừng ngay, nêu ảnh và shot, `out/` không đổi.
7. Phim đang làm dở trên app: `film pull thu-nen`, `remotion plates thu-nen`, `film push thu-nen --code` → việc trên app thấy nền, dù phim chưa có video.
