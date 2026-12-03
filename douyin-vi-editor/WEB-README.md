# Bàn dựng web

Giao diện web cục bộ dùng bộ quy tắc giao diện trong thư mục `../design` và gọi trực tiếp `pipeline.py`.

## Chạy

Sau khi clone, cài Python 3.11 và đặt FFmpeg/FFprobe trong PATH. Từ thư mục gốc của repo, tạo môi trường và cài thư viện:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install yt-dlp faster-whisper vieneu opencv-python numpy soundfile
```

Pipeline chạy với cấu hình mặc định. Để tùy chỉnh, sao chép `dich-long-tieng-video-trung/assets/cau_hinh.json` vào `douyin-vi-editor/cau_hinh.json`. Lần đầu nhận diện hoặc tạo giọng, các model cần được tải về.

Nhấp đúp `start_web.bat`, hoặc trong thư mục `douyin-vi-editor` chạy:

```powershell
..\.venv\Scripts\python.exe web_app.py
```

Mở `http://127.0.0.1:8765`.

## Luồng sử dụng

1. Dán link Douyin hoặc đường dẫn file MP4 và bấm **Bắt đầu xử lý**.
2. Pipeline chạy tải video, làm sạch và nhận diện lời Trung. Nó dừng ở công đoạn dịch như thiết kế gốc.
3. Mở **Dịch và kiểm tra**, nhập `sub_viet.srt`, bấm **Lưu và kiểm tra**.
4. Bấm **Dựng bản xem trước** để burn phụ đề Việt.
5. Duyệt video. Nếu ổn, bấm **Duyệt và làm tiếp** để tạo giọng Việt và bản cuối.
6. Tải MP4 ở công đoạn **Trộn tiếng và xuất bản**.

Server chỉ lắng nghe `127.0.0.1` theo mặc định. Không mở cổng này ra Internet vì API có quyền chạy pipeline và ghi file trong dự án.
