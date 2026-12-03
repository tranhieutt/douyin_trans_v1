# Lỗi hay gặp (đã gặp khi thử thật 01/12/2026)

| Báo lỗi | Nguyên nhân | Cách xử lý |
|---|---|---|
| `open() got an unexpected keyword argument 'metadata_errors'` | faster-whisper 1.2.1 đọc file qua thư viện `av`, bản `av` cài kèm vieneu không khớp | pipeline.py đã tách âm thanh bằng ffmpeg rồi đưa mảng số vào whisper. Nếu tự viết code khác, làm giống vậy |
| `UnicodeEncodeError: 'charmap' codec` | Windows ghi ra file/ống dẫn bằng bảng mã cp1252, không có chữ Việt | pipeline.py đã đặt stdout UTF-8. Với script khác: `set PYTHONIOENCODING=utf-8` |
| Sub Việt 3 dòng, che mặt | Cỡ chữ libass tính theo khung 288 dòng, cỡ 16 trên video dọc là quá to | Đã đặt cỡ 11 cho video dọc. Muốn nhỏ hơn: sửa `co = 11` trong hàm `burn` |
| Lỗi bộ lọc subtitles với đường dẫn `D:\...` | Dấu `:` của ổ đĩa phá cú pháp bộ lọc ffmpeg | Đã chạy ffmpeg trong thư mục video với đường dẫn tương đối `srt/sub_viet.srt` |
| `yt-dlp chay xong nhung khong thay file mp4` | Douyin bắt đăng nhập hoặc chặn | Đăng nhập Douyin trên Edge/Chrome, ghi `"cookies_trinh_duyet": "edge"` vào `cau_hinh.json`. Vẫn lỗi: `pip install -U yt-dlp` |
| `Fresh cookies (not necessarily logged in) are needed` (HTTP 403) | yt-dlp tải Douyin không có cookie | Từ 03/12/2026 pipeline tải Douyin bằng cookie `ttwid` ẩn danh trước, ít khi tới yt-dlp. Vẫn gặp thì dùng cookie trình duyệt hoặc `cookies.txt` (dòng dưới) |
| `Tai Douyin truc tiep loi (...)` | Douyin đổi trang share / chặn IP, hoặc là bài ảnh | Pipeline tự chuyển sang yt-dlp. Bài ảnh thì không có video để tải |
| `Failed to decrypt with DPAPI` | Edge/Chrome bản mới mã hóa cookie (app-bound), yt-dlp không giải mã được | Xuất `cookies.txt` bằng extension "Get cookies.txt LOCALLY", ghi `"cookies_trinh_duyet": "cookies.txt"`. Hoặc tự tải mp4 rồi chạy với đường dẫn file |
| `Invalid chroma_param radius value 20, must be >= 0 and < 17` ở bước 2 | Dải sub thấp (vd 70px trên video 1080p), bán kính boxblur 20 lớn hơn nửa chiều cao kênh màu | Đã sửa 03/12/2026: bán kính tự co theo chiều cao dải |
| Lời Trung lấn giọng Việt / nhạc nền quá to hoặc quá nhỏ | Mức trộn ở bước 7 chưa hợp video | Chỉnh `tieng_goc_khi_long`, `tieng_goc`, `giong_viet` trong `cau_hinh.json`, chạy `python pipeline.py buoc mux video_NN --lam-lai` |
| Dừng ở bước 4, mã thoát 3 | Chưa có `sub_viet.srt` hoặc sub chưa đạt quy tắc | Bình thường. Agent dịch theo SKILL.md rồi chạy lại |
| `so 120 o doan 2 khong thay trong sub Viet` | Bản dịch đổi hoặc bỏ số | Giữ nguyên số như bản gốc |
| `CANH BAO cau 3 ... tang toc 1.40` | Câu tiếng Việt đọc dài hơn khoảng thời gian có | Rút gọn câu sub đó, chạy `sua-sub` |
| Whisper nghe sai vài chữ | Model `small`, tiếng ồn, nhạc nền to | Đổi `"whisper_model": "medium"` (chậm hơn, cần RAM hơn) hoặc agent sửa theo ngữ cảnh khi dịch |
| Giọng Việt đọc sai từ (vd "chợ" thành "chậu") khi nghe lại bằng whisper | Có thể whisper nghe nhầm giọng TTS chứ TTS không đọc sai | Nghe bằng tai trước khi kết luận và sửa |

## Số đo thật (video thử 17 giây, 720x1280, 4 câu)

- Bước 6 + 7: 22,9 giây, RAM đỉnh 1.226 MB (gồm tải model VieNeu).
- `lech` (5, 6, 7): 20,2 giây. `sua-voice` (6, 7): 13,7 giây (chỉ đổi tốc độ, không đọc lại câu nào).
- Bước 1 đến 3 (chép file, che sub, whisper small): whisper 7,2 giây cho 17 giây video.
- Máy: i5 gen 10, 8 GB RAM, không GPU, Windows 11.

## Video có sub tiếng Trung nhưng không bị làm mờ

Thử thật 02/12/2026 với 1 video Douyin thật: sub chữ nhỏ ở khoảng 76–81% chiều cao, người đứng che nửa dưới khung hình, hàm tự dò báo "khong thay sub cung" và chép nguyên video. Cách xử lý:

1. Xuất 1 khung hình: `ffmpeg -ss 3 -i input/video_01.mp4 -frames:v 1 khung.jpg`, xem sub nằm từ đâu đến đâu theo chiều cao.
2. Ghi vào `cau_hinh.json`: `"vung_sub": [0.755, 0.81]` (tỷ lệ chiều cao, nới rộng mỗi phía khoảng 1%).
3. Chạy lại: `python scripts/pipeline.py run input/video_01.mp4 --ten video_01 --lam-lai`.

