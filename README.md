# 1011

Trang GitHub Pages: https://playmakerino.github.io/1011/ (mục lục ở `index.html`).

| Thư mục | Nội dung | Địa chỉ web |
|---|---|---|
| `avocado-tv/` | Avocado TV: trang xem video (`index.html`), dữ liệu `tiktok/` và `drive/`, app Android bọc trang (`android/`, build thành `tv.apk`), script cập nhật dữ liệu (`scripts/`) | `/1011/avocado-tv/` |
| `tre-em/` | Trò chơi cho trẻ: Cân Đĩa, Đồng Hồ, Đố Giờ. Trên tivi mở bằng ô "Đồng hồ" của launcher 1011 TV (mở vào Hôm Nay của `man-hinh/`, thanh nhỏ ở giữa phía trên chuyển giữa Hôm Nay, Đồng Hồ, Đố Giờ); `tv-nav.js` cho điều khiển bằng remote | `/1011/tre-em/` |
| `fingerstyle/` | Tab guitar fingerstyle | `/1011/fingerstyle/...` |
| `btvn/` | Bài tập về nhà: một trang, mở thường là trang bố mẹ đăng tin nhắn và ảnh bài mẫu của cô (Firebase `/btvn`), mở với `?tv` là trang con xem trên tivi (ô "Bài tập" của launcher 1011 TV) | `/1011/btvn/` |
| `tieng-anh/` | Học tiếng Anh bằng cách nghe, chép ra giấy, kiểm tra rồi nói theo từng câu của video YouTube (`index.html`, `engine.js`, bài học ở `lessons/`, thêm bài bằng `tools/make_lesson.py`). Trên tivi mở bằng ô "Tiếng Anh" của launcher 1011 TV | `/1011/tieng-anh/` |
| `man-hinh/` | Đường thời gian các hoạt động trong ngày, xem trên tivi (`index.html`, hình vẽ các hoạt động trong `hinh.js`). Sửa bằng giọng nói qua session Claude trên đám mây, session chạy `lich.py` để ghi vào Firebase `/manhinh/<mã tivi>`. Cũng là tab "Hôm Nay" trong thanh chuyển trang của hai trang đồng hồ (`tre-em/tv-nav.js`) | `/1011/man-hinh/` |
| `1011-tv/` | Launcher 1011 TV cho hộp FPT Play 650 (không phải trang web; xem `1011-tv/README.md`) | |
| `thuyetminh/` | Công cụ thuyết minh tiếng Việt cho phim tiếng Trung (`tools/dub.py`: nhận dạng lời, dịch, đọc giọng ElevenLabs, ghép). Video và bản dịch từng tập không lên git | |

## Tự động (`.github/workflows/`)

- `apk.yml`: mỗi lần `avocado-tv/android/` thay đổi, build `avocado-tv/tv.apk` và commit lại.
- `tiktok.yml`: mỗi tuần (thứ Bảy 00:17 giờ Việt Nam) cập nhật `avocado-tv/tiktok/` (video mới và ảnh thu nhỏ).
- `drive-assets.yml`: khi `avocado-tv/drive/*.json` đổi, chép ảnh và phụ đề vào `avocado-tv/drive/assets/`.
