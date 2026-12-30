# 1011

Trang GitHub Pages: https://playmakerino.github.io/1011/ (mục lục ở `index.html`).

| Thư mục | Nội dung | Địa chỉ web |
|---|---|---|
| `avocado-tv/` | Avocado TV: trang xem video (`index.html`), dữ liệu `tiktok/` và `drive/`, app Android bọc trang (`android/`, build thành `tv.apk`), script cập nhật dữ liệu (`scripts/`) | `/1011/avocado-tv/` |
| `dong-ho/` | Ô "Đồng hồ" của launcher 1011 TV, ba tab: Hôm Nay (`hom-nay.html`, hình vẽ trong `hinh.js`), Đồng Hồ (`dong-ho.html`), Đố Giờ (`do-gio.html`). Hôm Nay là đường thời gian các hoạt động trong ngày, sửa bằng giọng nói qua session Claude trên đám mây: session chạy `lich.py` để ghi vào Firebase `/manhinh/<mã tivi>`. `tv-nav.js` là thanh chuyển tab và cho điều khiển bằng remote | `/1011/dong-ho/` |
| `can-dia/` | Trò chơi Cân Đĩa | `/1011/can-dia/` |
| `fingerstyle/` | Tab guitar fingerstyle | `/1011/fingerstyle/...` |
| `btvn/` | Bài tập về nhà: một trang, mở thường là trang bố mẹ đăng tin nhắn và ảnh bài mẫu của cô (Firebase `/btvn`), mở với `?tv` là trang con xem trên tivi (ô "Bài tập" của launcher 1011 TV) | `/1011/btvn/` |
| `btvn/doc-chep/` | Đọc chép: ảnh trang vở chính tả, mỗi từ dán một miếng băng giấy có nút nghe (giọng ElevenLabs "tmp vtv") và nút hiện đáp án (bóc băng). Bài ở `bai/`, giọng dùng chung ở `giong/`, thêm bài bằng `tools/lam_bai.py`; trang mở bài mới nhất, bài cũ mở bằng `?bai=<tên>` | `/1011/btvn/doc-chep/` |
| `tieng-anh/` | Học tiếng Anh bằng cách nghe, chép ra giấy, kiểm tra rồi nói theo từng câu của video YouTube (`index.html`, `engine.js`, bài học ở `lessons/`, thêm bài bằng `tools/make_lesson.py`). Trên tivi mở bằng ô "Tiếng Anh" của launcher 1011 TV | `/1011/tieng-anh/` |
| `1011-tv/` | Launcher 1011 TV cho hộp FPT Play 650 (không phải trang web; xem `1011-tv/README.md`) | |

## Tự động (`.github/workflows/`)

- `apk.yml`: mỗi lần `avocado-tv/android/` thay đổi, build `avocado-tv/tv.apk` và commit lại.
- `tiktok.yml`: mỗi tuần (thứ Bảy 00:17 giờ Việt Nam) cập nhật `avocado-tv/tiktok/` (video mới và ảnh thu nhỏ).
- `drive-assets.yml`: khi `avocado-tv/drive/*.json` đổi, chép ảnh và phụ đề vào `avocado-tv/drive/assets/`.
