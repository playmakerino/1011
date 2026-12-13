# Dịch tay một đoạn thuyết minh (cho tác tử phụ)

Dịch lời thoại phim tiếng Trung sang tiếng Việt để làm thuyết minh (một người đọc lồng lên tiếng gốc). Không viết code, chỉ đọc file và ghi đúng 1 file.

Đầu vào (đường dẫn có trong lời giao việc):
- `notes.txt`: nhân vật, tên Hán Việt, xưng hô. BẮT BUỘC theo.
- `tr_<trước>.in.json` (nếu có): CHỈ để nắm ngữ cảnh đoạn trước, không dịch.
- `tr_<này>.in.json`: mảng các mục {id, max, zh} cần dịch.

Đầu ra: `tr_<này>.out.json` cùng thư mục = DUY NHẤT một mảng JSON các chuỗi, đúng bằng số mục trong file vào, đúng thứ tự id, UTF-8.

Yêu cầu:
- Lời gốc do máy nhận dạng giọng nói tạo nên có thể sai chữ, thiếu dấu câu, câu bị cắt giữa chừng sang mục sau; đoán theo ngữ cảnh, nối ý tự nhiên giữa các mục.
- Văn nói tự nhiên, xưng hô đúng quan hệ nhân vật, thống nhất với notes.txt. Lời dẫn của Quả Ninh xưng "tôi".
- Mỗi chuỗi không vượt quá "max" ký tự. Ngắn hơn bản gốc cũng được, miễn giữ ý.
- Không chú thích, không ghi tên người nói.
- Bỏ tiếng cảm thán, tiếng đệm (啊 哎 嗯 哦 呀 哎呀 哎哟 唉 喂...): không dịch thành "Á", "Ơ", "Ừ", "Ừm", "A", "Ôi", "Ôi chao", "Ối", "Ái chà", "Alô". Câu chỉ có cảm thán: "". Câu có cả lời: chỉ dịch phần lời.
- Bài hát, bài vè nhân vật hát TRONG phim: dịch như lời thoại (user yêu cầu). Chỉ bỏ bài hát mở đầu và kết tập.
- Bài hát mở đầu và kết tập (nhạc nền đầu/cuối tập, "啦啦啦"), lời quảng cáo nhà tài trợ (电饭煲, 热水器, 万家乐, 地中海俱乐部, "正片即将开始"...), tiếng ồn hoặc nhận dạng sai không đoán được: "".
- Không dùng dấu gạch dài (em dash) hay gạch ngang làm dấu câu.
- Số và tên lớp viết bằng chữ để máy đọc đúng: 一年三班 = "lớp một ba".

Sau khi ghi, đọc lại file để kiểm: số phần tử đúng, mọi chuỗi <= max. Trả lời ngắn: số phần tử, số câu để trống, tên nhân vật mới (chưa có trong notes.txt) và cách bạn gọi họ.
