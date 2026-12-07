# Bắt đầu

Xưởng là gì, gồm những phần nào, và hai cách làm việc: bấm trên app hoặc nói chuyện với Claude.

## Xưởng làm được gì

claude-Utube là một **xưởng phim cho Claude**. Xưởng làm hai việc:

1. **Học phong cách** của một kênh YouTube (hoặc vài video mẫu) bằng cách đo từng khung hình: cỡ cảnh, góc máy, màu, nhịp cắt, máy quay, âm thanh. Kết quả là một bản phong cách 11 mục, có số đo làm bằng chứng, lưu trong `my-styles/`.
2. **Làm phim bằng code** theo phong cách đó, hoặc theo một phong cách có sẵn trong thư viện. Mọi hình đều do code vẽ: không dùng AI tạo ảnh hay tạo video.

Mỗi phim đi qua cùng một chuỗi bước: ý tưởng → kịch bản → giọng đọc → bảng shot → dựng hình → âm thanh → kiểm tra → bản cuối → gói đăng YouTube.

## Ba bộ máy dựng hình

| Bộ máy | Dùng khi | Ghi trong `films/<phim>/film.json` |
|---|---|---|
| Trang web (thư viện) | Phim giải thích, đồ hoạ chữ, phong cách của thư viện | không có tệp, hoặc `"engine": "page"` |
| Remotion | Phim hoạt hình 2D vẽ bằng React, tập What If ngắn và dài | `"engine": "remotion"` |
| After Effects + Blender | Phim nhân vật có cận mặt, thoại, cảnh 3D | `"engine": "ae"` |

Mỗi phim dùng **một** bộ máy. Bài [Video Remotion](06-video-remotion.md) nói kỹ về Remotion, bộ máy dùng nhiều nhất hiện nay.

## Hai cách làm việc

**Cách 1: dùng app.** Mở app desktop, hoặc chạy app trên máy:

```sh
sh bin/studio app start
```

Lệnh in ra `URL: http://127.0.0.1:<cổng>`. Mở địa chỉ đó trong trình duyệt. Lần đầu mở: tạo tài khoản chủ xưởng, rồi vào **AI accounts** đăng nhập tài khoản Claude của chính bạn. Xem bài [Dùng app](03-dung-app.md).

**Cách 2: nói chuyện với Claude Code** trong thư mục dự án (VS Code hoặc terminal). Bạn nói bằng lời thường, ví dụ "làm video What If về sống dưới hầm 1000 ngày" hoặc "học phong cách của kênh …", và Claude chạy các lệnh của xưởng thay bạn. Xem bài [Làm việc với agent](02-lam-viec-voi-agent.md).

Hai cách dùng chung dữ liệu: khi app đang chạy, việc Claude làm trong chat cũng hiện trên app, và bạn duyệt được ngay trên app.

## Những thư mục cần biết

| Thư mục | Chứa gì | Vào git? |
|---|---|---|
| `films/<phim>/` | Mọi thứ của một phim: kịch bản, giọng, code shot, video | Không |
| `my-styles/<tên>/` | Phong cách học được và template phim | Có |
| `channels/<kênh>/` | Hồ sơ kênh, bài học sau mỗi phim | Có |
| `references/<bộ>/` | Video mẫu đã tải để học (chỉ dùng nội bộ) | Không |
| `docs/guide/` | Chính các bài hướng dẫn này | Có |

## Đọc tiếp

- [Học phong cách của một kênh mới](04-hoc-kenh-moi.md)
- [Làm một video](05-lam-mot-video.md)
- [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md)
- [Cập nhật app desktop](08-cap-nhat-app.md)
