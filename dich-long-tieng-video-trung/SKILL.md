---
name: dich-long-tieng-video-trung
description: Biến video tiếng Trung (link Douyin hoặc file mp4 của bạn) thành video có phụ đề tiếng Việt và giọng đọc tiếng Việt. Chạy 7 bước tải video, che sub Trung, nghe tiếng Trung, dịch, gắn sub Việt, đọc giọng Việt, ghép tiếng; có chế độ duyệt sub trước khi lồng tiếng. Dùng khi người dùng gửi link Douyin hoặc video tiếng Trung và muốn dịch sub, lồng tiếng Việt, sửa sub, sửa giọng, chỉnh lệch timing, giữ nhạc nền hoặc chỉnh độ to tiếng gốc.
license: MIT
metadata:
  author: Duy AI Lab (duyailab.com)
  version: "1.0"
  tested: "01/12/2026, Windows 11, i5 gen 10, 8 GB RAM, không GPU"
---

# Dịch và lồng tiếng Việt cho video tiếng Trung

Chỉ làm với video người dùng sở hữu hoặc được phép dùng lại. Nếu người dùng nói rõ là lấy video của người khác để đăng lại mà chưa xin phép, nhắc một câu: đăng lại khi chưa được phép là vi phạm bản quyền và quy định của nền tảng, rồi hỏi họ đã có quyền chưa.

## Chuẩn bị (làm một lần)

1. Kiểm tra: `python --version` (cần 3.10 trở lên), `ffmpeg -version`.
2. Cài thư viện: `pip install yt-dlp faster-whisper vieneu opencv-python numpy soundfile`
3. Tạo thư mục dự án (ví dụ `douyin-vi-editor`), chép `scripts/pipeline.py` của skill này vào đó. Mọi lệnh chạy **trong thư mục dự án**.
4. Lần đầu chạy, faster-whisper tải model `small` (khoảng 460 MB) và VieNeu tải model giọng; cần mạng.

Cấu trúc tự tạo ra:

```
input/video_01.mp4            video gốc
output/video_01/
  video_clean.mp4             đã che sub Trung (hoặc bản chép nếu không có sub)
  srt/transcript_zh.srt       lời tiếng Trung
  srt/sub_viet.srt            sub Việt (agent viết ở bước 4)
  video_sub.mp4               đã gắn sub Việt
  voice_viet.wav              giọng Việt khớp timing
  final/video_final.mp4       bản cuối, giữ tiếng gốc và tự hạ nhỏ khi có giọng Việt
  log.txt                     nhật ký từng bước
```

Bước nào đã có file kết quả thì bỏ qua. Không tự xóa file trung gian.

## Chọn chế độ theo câu người dùng

| Người dùng nói | Lệnh |
|---|---|
| Gửi 1 link, không nói chế độ | Hỏi: "Chạy duyệt (dừng sau bước 5 để xem sub) hay full?" |
| "duyệt" + link | `python pipeline.py run <link> --mode duyet` |
| "full" + link | `python pipeline.py run <link> --mode full` |
| Nhiều link | Ghi vào `links.txt` mỗi dòng 1 link, `python pipeline.py batch links.txt` (mặc định dừng sau bước 5) |
| "ok", "duyệt xong", "làm tiếp video_01" | `python pipeline.py tiep video_01` |
| "sửa sub" + file srt mới | `python pipeline.py sua-sub video_01 <file.srt>` (chạy lại 5, 6, 7) |
| "sửa voice", "đọc nhanh hơn" + tốc độ | `python pipeline.py sua-voice video_01 --toc-do 1.1` (chạy lại 6, 7) |
| "sub lệch timing X giây" | `python pipeline.py lech video_01 X` (sub hiện muộn thì X âm, sớm thì X dương; chạy lại 5, 6, 7) |

Link có thể là file mp4 trên máy: `python pipeline.py run "D:\video\clip.mp4" --mode duyet`.

## 7 bước

1. **download**: link Douyin (`douyin.com/video/<id>`, `?modal_id=<id>`, `v.douyin.com/...`, `iesdouyin.com/share/video/<id>` hoặc cả đoạn chữ chia sẻ copy từ app) được tải thẳng **không cần cookie trình duyệt**, bản không watermark 1080p (không có thì 720p), theo cách của PR tranhieutt/Hanzi-Cozy-Diary#47: xin cookie `ttwid` ẩn danh ở ttwid.bytedance.com → trang share `iesdouyin.com` (UA điện thoại) → `window._ROUTER_DATA` → `aweme.snssdk.com/aweme/v1/play/?video_id=...&ratio=1080p` 302 sang CDN → tải không gửi Referer. Log ghi mô tả video (thường có tên nhân vật, dùng khi dịch). Bài ảnh thì báo lỗi. Cách này lỗi thì tự chuyển sang yt-dlp (`-f bv*+ba/b`). yt-dlp báo `Fresh cookies ... are needed` (403) thì cần cookie: ghi `"cookies_trinh_duyet": "edge"` (hoặc chrome) vào `cau_hinh.json`. Edge/Chrome bản mới mã hóa cookie nên yt-dlp hay báo `Failed to decrypt with DPAPI`; khi đó người dùng xuất `cookies.txt` (extension "Get cookies.txt LOCALLY", mở trang video Douyin rồi Export) vào thư mục dự án và ghi `"cookies_trinh_duyet": "cookies.txt"` (giá trị kết thúc bằng `.txt` được hiểu là file cookie). Không tải được thì nhờ người dùng tự tải mp4 rồi chạy với đường dẫn file.
2. **clean**: dò sub cứng ở 1/3 dưới khung hình. Có thì làm mờ dải đó, ghi `vung_sub.json` để bước 5 đặt sub Việt đè lên. Không có thì chép nguyên. Log báo "khong thay sub cung" mà video có sub Trung (người đứng che phần dưới hay làm hàm dò trượt): agent xuất 1 khung hình, xem sub nằm ở bao nhiêu % chiều cao, ghi `"vung_sub": [tu, den]` vào `cau_hinh.json` rồi chạy lại riêng bước này: `python pipeline.py buoc clean video_NN --lam-lai`. Mẹo đo vùng sub: cắt dải đáy mỗi giây ghép thành lưới (`fps=1,crop=...,tile=2x12`) để xem sub nằm ở đâu, đồng thời đọc luôn chữ sub cứng cho bước 4.
3. **transcribe**: faster-whisper `small`, CPU int8, tiếng Trung, lọc khoảng lặng.
4. **translate**: **agent tự dịch** (xem mục dưới). Script chỉ kiểm file agent viết; chưa đạt thì dừng với mã thoát 3 và in lỗi.
5. **burn**: chữ trắng, viền đen, đậm, dưới giữa, 1 đến 2 dòng. Video dọc cỡ 11, ngang cỡ 16 (đơn vị libass, không phụ thuộc độ phân giải).
6. **tts**: VieNeu v3 Turbo, giọng nữ Bắc "Trúc Ly", tốc độ 1.0. Mỗi câu đặt đúng mốc bắt đầu của sub. Câu đọc dài hơn khoảng trống tới câu sau thì tăng tốc riêng câu đó (tối đa 1,5 lần) và ghi CANH BAO vào log. Chỉ đọc lại câu nào đổi chữ.
7. **mux**: ghép giọng Việt vào video có sub, AAC 192k. Mặc định **giữ tiếng gốc** (nhạc nền + lời gốc) ở mức `tieng_goc` 0.7 và tự hạ xuống `tieng_goc_khi_long` 0.12 (khoảng -18 dB) ở chỗ giọng Việt đang đọc: dò chỗ có giọng trên chính `voice_viet.wav` (khung 10 ms), hạ trước 0,15 giây, giữ nhỏ thêm 0,4 giây sau câu, lên xuống mượt 0,25 giây. Giọng Việt nhân `giong_viet` 1.4; tổng vượt đỉnh thì hạ cả bản trộn để không vỡ tiếng. `tieng_goc: 0` thì tắt hẳn tiếng gốc như bản cũ. Chỉnh mức xong chạy lại riêng bước 7 (vài giây, không đọc lại giọng): `python pipeline.py buoc mux video_NN --lam-lai`.

## Bước 4: quy tắc dịch (agent làm)

Khi `run` dừng ở bước 4 với dòng `>> Agent: dich ...`:

1. Đọc `output/video_NN/srt/transcript_zh.srt`.
2. Viết `output/video_NN/srt/sub_viet.srt` theo quy tắc:
   - Dịch theo nghĩa, tiếng Việt nói tự nhiên như người Việt nói, không dịch từng chữ.
   - Mỗi câu sub tối đa 15 từ. Câu dài thì tách 2 câu, chia thời gian theo tỷ lệ độ dài, câu sau bắt đầu ngay khi câu trước kết thúc.
   - Giữ nguyên số, tên người, tên thương hiệu, đơn vị tiền (元 dịch là "tệ").
   - Không thêm ý không có trong bản gốc. Không bỏ trống câu nào.
   - Dịch theo ngữ cảnh cả video: đọc hết transcript trước khi dịch câu đầu.
   - Whisper có thể nghe nhầm chữ đồng âm; câu nào vô nghĩa thì chọn nghĩa hợp ngữ cảnh nhất và báo người dùng câu đó.
   - Video có sub Trung cứng: đọc chữ sub cứng (lưới dải đáy ở bước 2) và dịch theo chữ đó, vì nó đúng hơn whisper (thử thật: whisper nghe 知了猴 thành 鸡料猴, nghe tên 表彪 thành 桑彪/上标). Câu có trên sub cứng mà whisper bỏ sót cũng dịch, lấy mốc thời gian theo lúc chữ hiện.
   - Câu chỉ có tiếng kêu (嗯, 哼, 啊哈, 汪汪汪, 嘿嘿嘿) thì bỏ, để TTS không đọc tiếng kêu; vẫn phải phủ hết các đoạn trong transcript.
   - Giữ timing của transcript, chỉ đổi khi tách câu.
3. Chạy `python pipeline.py kiem-dich video_NN`. In `DAT` thì chạy lại lệnh `run` cũ (bước 1 đến 3 tự bỏ qua). In `CHUA DAT` thì sửa đúng các lỗi được liệt kê rồi kiểm lại.

## Sau khi chạy xong

- Chế độ duyệt: báo người dùng mở `output/video_NN/video_sub.mp4` và `srt/sub_viet.srt`, chờ họ nói ok hoặc sửa.
- Đọc `log.txt`, báo các dòng CANH BAO (câu bị tăng tốc). Tăng tốc trên 1,3 lần nghe đã gấp: đề xuất rút gọn câu sub đó rồi `sua-sub`.
- Báo đường dẫn `final/video_final.mp4`, thời lượng, và câu nào whisper nghe không chắc.

## Cấu hình (`cau_hinh.json` trong thư mục dự án, không bắt buộc)

```json
{"whisper_model": "small", "giong": "Trúc Ly", "toc_do": 1.0, "max_tu": 15, "cookies_trinh_duyet": "", "vung_sub": null,
 "tieng_goc": 0.7, "tieng_goc_khi_long": 0.12, "giong_viet": 1.4}
```

- `whisper_model`: `base` nhanh hơn nhưng sai nhiều hơn; `medium` chính xác hơn, cần nhiều RAM hơn. Máy 8 GB đang mở nhiều ứng dụng (còn dưới khoảng 1,5 GB RAM trống) thì `small` có thể báo `mkl_malloc: failed to allocate memory`: đóng bớt ứng dụng hoặc dùng `base`. Video có sub Trung cứng thì agent đối chiếu transcript với chữ trên khung hình để sửa chỗ whisper nghe nhầm.
- `vung_sub`: `[tu, den]` theo tỷ lệ chiều cao, ví dụ `[0.755, 0.81]`. Khai tay khi hàm tự dò không thấy sub cứng.
- `cookies_trinh_duyet`: `edge`/`chrome` để yt-dlp đọc cookie trình duyệt, hoặc đường dẫn file `cookies.txt` khi gặp lỗi DPAPI.
- `tieng_goc`, `tieng_goc_khi_long`, `giong_viet`: mức tiếng gốc lúc không lồng tiếng, lúc có giọng Việt, và mức giọng Việt (xem bước 7). Lời Trung còn lấn giọng Việt: giảm `tieng_goc_khi_long`. Nhạc nền quá nhỏ: tăng `tieng_goc`.
- `giong`: để trống thì tự chọn giọng nữ Bắc đầu tiên. Giọng nữ Bắc khác có trong VieNeu 3.8.6: Mai Anh, Ngọc Huyền, Ngọc Linh, Đoan Trang, Quỳnh Anh.

## Lỗi hay gặp

Xem `references/loi-thuong-gap.md`.

## Giới hạn

- Bước 2 làm mờ dải sub, không xóa sạch chữ như video-subtitle-remover (VSR). VSR cần máy mạnh, chưa thử trên máy 8 GB không GPU. Sub Việt được đặt đè lên dải mờ nên vẫn xem ổn.
- Sub cứng nằm giữa hoặc trên khung hình thì bước 2 không dò ra.
- Giọng đọc là TTS, không phải người lồng tiếng; không giữ cảm xúc của giọng gốc.
- Nhạc nền và lời gốc nằm chung một kênh nên bị hạ cùng nhau khi có giọng Việt; lời Trung vẫn nghe lờ mờ phía dưới (đặt `tieng_goc_khi_long: 0` để tắt hẳn lúc lồng tiếng, khi đó nhạc nền cũng tắt theo).
