# KẾ HOẠCH VÀ GIAO VIỆC

Đề tài: Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning · Cập nhật 18/12/2026

Tài liệu cho cả nhóm. Mỗi người có thêm một file riêng (01–04) ghi chi tiết từng bước. Issue trên GitHub là nơi theo dõi; file này giải thích vì sao và làm thế nào.

## 1. Dự án đang ở đâu (18/12)

- Dữ liệu: khoảng 161.000 mẫu từ CSIC 2010, SR-BH 2020, HttpParams và 2 nguồn tự sinh (hardneg, sqli_aug), đã loại trùng, chia 60/20/20 theo cụm.
- Mô hình: đã thử baseline luật, Logistic Regression, Linear SVM, Random Forest, XGBoost, mỗi cái với A / B / AB.
- Mô hình đang dùng trong app: XGBoost AB. Trên tập test: recall 0,998, F1 0,978, **FPR 3,0%** (mục tiêu ≤ 2%).
- App Streamlit chạy được: dán request, tải log, mẫu có sẵn, cảnh báo, thanh ngưỡng.
- Điểm yếu đã biết: báo nhầm cao ở ký hiệu và mật khẩu (~36%), tên có dấu nháy (~10%); SQLi dính liền giá trị trong cookie bắt kém (~90%); nhãn SQLi của CSIC do luật gán.

## 2. Lịch ba giai đoạn

| Giai đoạn | Thời gian | Kết quả phải có |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng (28/12), mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Sau 31/12 không thêm tính năng mới |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Chạy thử toàn bộ từ dữ liệu thô đến cảnh báo trên app, sửa lỗi, chốt số liệu, bản nháp báo cáo đủ các phần |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày và demo với thầy, sửa theo góp ý, nộp bản cuối ngày 18/01 |

**Ngày đóng băng dữ liệu: 28/12.** Sau ngày này không đổi dữ liệu và đặc trưng nữa, để Linh chạy bảng so sánh cuối và Duy Anh train mô hình cuối trên cùng một bản.

## 3. Ai làm gì

| Người | Issue | Việc | Hạn | Chờ ai / Ai chờ |
|---|---|---|---|---|
| Cả nhóm | #4 | Chốt các câu hỏi về quy tắc gán nhãn (gồm câu hỏi backtick) | 21/12 | Long cần để làm #5, #7 |
| Long | #5 | Kiểm tay nhãn đủ 5 nguồn và nhóm "tấn công khác" của CSIC | 21/12 | Chờ dữ liệu gốc từ Duy Anh |
| Long | #6 | Xung đột nhãn SR-BH và meta_only_auc 0,65 | 24/12 | Duy Anh đóng băng dữ liệu 28/12 |
| Long | #7 | Tập vàng ~600 mẫu gán tay | 29/12 | Linh chấm trên tập vàng 30/12 |
| Cường | #8 | So sánh đặc trưng A/B/AB, chọn cấu hình TF-IDF | 23/12 | Cường làm #9 trên cấu hình này |
| Cường | #9 | Giảm báo nhầm: ký hiệu, mật khẩu, dấu nháy, từ khóa SQL; SQLi trong cookie | 27/12 | Đóng băng 28/12; Linh và Duy Anh chờ |
| Cường | #13 | Giao diện: ngưỡng từ 1%, ngưỡng đề xuất, tự nạp lại mô hình | 30/12 | Duy Anh ghép mô hình cuối 31/12 |
| Linh | #11 | Bản 1: đọc hiểu bảng so sánh chạy lại ngày 18/12 | 22/12 |  |
| Linh | #10 | Sửa cách chọn ngưỡng (val 2% nhưng test 5%) | 26/12 | Duy Anh dùng cho mô hình cuối |
| Linh | #11 | Bản cuối: so sánh nhiều seed, biểu đồ, kết luận chọn mô hình | 30/12 | Chờ đóng băng 28/12 và tập vàng 29/12 |
| Duy Anh |  | Gửi dữ liệu gốc; review PR mỗi ngày | 19/12, liên tục |  |
| Duy Anh |  | Dựng lại và đóng băng dữ liệu | 28/12 | Chờ #6, #9 |
| Duy Anh | #12 | Mô hình cuối, chấm stress_v3 | 31/12 | Chờ #10, #11 |
| Duy Anh | #14 | Kiểm thử đầu cuối, tổng hợp số liệu | 01/01 – 10/01 | Cả nhóm sửa lỗi |

## 4. Các luồng chạy song song

Bốn người làm song song từ 19/12. Các điểm phải chờ nhau: #4 → #5, #7 (quy tắc gán nhãn); #8 → #9 (cấu hình đặc trưng); #6, #9 → đóng băng 28/12 → #11 bản cuối → #12 mô hình cuối; #7 → #11 (chấm trên tập vàng); #10 → #12 (cách chọn ngưỡng).

| Thời gian | Long | Cường | Linh | Duy Anh |
|---|---|---|---|---|
| 19 – 21/12 | #5 kiểm tay nhãn; #4 cùng nhóm | Cài môi trường; #8 bắt đầu | Cài môi trường; đọc bảng so sánh | Gửi dữ liệu; review PR #5; sửa issue |
| 22 – 24/12 | #6 xung đột nhãn SR-BH | #8 xong 23/12; bắt đầu #9 | #11 bản 1 (22/12); #10 | Review; khung báo cáo |
| 25 – 27/12 | #7 tập vàng | #9 xong 27/12; bắt đầu #13 | #10 xong 26/12 | Review #10, #9; gán chéo tập vàng |
| 28/12 | #7 tập vàng | #13 | Chạy so sánh trên bản đóng băng | Đóng băng dữ liệu |
| 29 – 31/12 | #7 xong 29/12; data card | #13 xong 30/12 | #11 bản cuối 30/12 | #12 mô hình cuối 31/12 |
| 01 – 10/01 | Sửa lỗi dữ liệu; viết phần Dữ liệu | Sửa lỗi app; viết phần Đặc trưng, Giao diện | Biểu đồ; viết phần So sánh | #14 kiểm thử; ghép báo cáo |
| 11 – 18/01 | Trình bày phần dữ liệu | Trình bày đặc trưng, demo | Trình bày so sánh | Trình bày tổng quan, điều phối |

## 5. Mốc kiểm tra

| Ngày | Phải có |
|---|---|
| 21/12 | Ai cũng chạy được code và test trên máy mình. #4 chốt. PR #5 đã mở |
| 24/12 | Họp ngắn: mỗi người cho xem ít nhất một kết quả. Ai chưa có PR thì chia lại việc ngay |
| 27/12 | Mỗi người có ít nhất 1 PR do chính mình viết, đã merge. #9, #10 xong |
| 28/12 | Đóng băng dữ liệu và đặc trưng |
| 31/12 | Mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Dừng thêm tính năng |
| 10/01 | Không còn lỗi chặn demo; số liệu cuối có mã commit; bản nháp báo cáo đủ các phần |
| 18/01 | Nghiệm thu xong, nộp bản cuối |

## 6. Nếu bị trễ thì cắt gì

Lịch rất sát (13 ngày, có Giáng sinh và Tết dương lịch). Thứ tự cắt, quyết ở buổi họp 24/12 hoặc 28/12:

1. Tập vàng giảm từ ~600 xuống ~300 mẫu.
2. Bảng so sánh chạy 3 seed thay vì 5.
3. Giao diện #13 chỉ làm thanh ngưỡng từ 1%; bỏ tự nạp mô hình.
4. #6 chỉ ghi nguyên nhân vào báo cáo, không sửa code.

**Không cắt:** #9 giảm báo nhầm, #10 sửa ngưỡng, mô hình cuối, 5 chức năng của app.

## 7. Thuật ngữ

| Thuật ngữ | Nghĩa dễ hiểu |
|---|---|
| Nhãn (label) | 0 = request bình thường, 1 = có dấu hiệu SQL Injection, -1 = tấn công khác (XSS...), không dùng để học |
| Tập train / validation / test | Train là sách để mô hình học. Validation là đề luyện, dùng để chọn ngưỡng và cấu hình. Test là đề thi, chỉ chấm một lần cuối, không bao giờ dùng để chỉnh |
| Recall | Trong 100 request tấn công, mô hình bắt được bao nhiêu. Mục tiêu ≥ 95 |
| FPR (báo nhầm) | Trong 100 request bình thường, mô hình báo nhầm là tấn công bao nhiêu. Mục tiêu ≤ 2. Hiện là 3, chưa đạt |
| Precision | Trong các cảnh báo mô hình đưa ra, bao nhiêu phần trăm là tấn công thật |
| F1 | Một con số gộp precision và recall. Mục tiêu ≥ 0,95 |
| Ngưỡng (threshold) | Mô hình cho mỗi request một điểm 0–1. Điểm ≥ ngưỡng thì báo tấn công. Hạ ngưỡng: bắt nhiều hơn nhưng báo nhầm nhiều hơn |
| Đặc trưng nhóm A | 16 con số đếm từ request do người viết luật nghĩ ra: độ dài, số dấu nháy, có "union select" không, có comment không... |
| Đặc trưng nhóm B | TF-IDF n-gram ký tự: cắt request thành các cụm 2–5 ký tự liên tiếp và đếm, để mô hình tự tìm mẫu |
| A / B / AB | Ba cấu hình đặc trưng: chỉ A, chỉ B, cả hai |
| Seed | Số khởi tạo ngẫu nhiên. Chạy nhiều seed để chắc kết quả không phải do may |
| hardneg | Request bình thường nhưng trông giống tấn công, nhóm tự sinh: tên O'Brien, mật khẩu nhiều ký hiệu, chữ có "select"... |
| sqli_aug | Mẫu SQLi nhóm tự sinh cho các kiểu còn thiếu: dò số cột ORDER BY, con số + dấu nháy |
| Tập vàng (gold) | Mẫu do người gán nhãn tay, độc lập với luật. Dùng để chấm điểm lần cuối, không dùng để học |
| Stress test (bộ 100k) | 100.000 request chia theo nhóm (kiểu payload, vị trí, kiểu mã hóa, nhóm bẫy) để xem mô hình yếu ở đâu |
| Đóng băng dữ liệu | Sau 28/12 không ai đổi dữ liệu hay đặc trưng nữa, để mọi số liệu cuối được tính trên cùng một bản |
| PR (pull request) | Yêu cầu gộp nhánh của mình vào main. Phải qua CI xanh và trưởng nhóm duyệt |

## 8. Quy tắc làm việc

- Mỗi việc làm trên một nhánh riêng, tên dạng `ten/viec`, ví dụ `long/kiem-tay-nhan`. Không đẩy thẳng lên main.
- Mở PR, dòng đầu phần mô tả ghi `Closes #<số issue>`. Chờ CI xanh, trưởng nhóm duyệt, merge bằng **Squash and merge**.
- "Xong" là có cái cho người khác xem được: PR đã merge, file kết quả, hoặc chạy được. "Đang làm" không tính.
- Vướng quá 1 ngày thì nhắn nhóm ngay, kể cả khi chỉ là chưa cài được môi trường.
- Không commit dữ liệu (`data/raw`, `data/processed`, `data/stress`), file mô hình (`*.joblib`), `PROJECT_LOG.md`, bí mật.
- Số liệu đưa vào báo cáo chỉ lấy từ file trong `results/` có mã commit trong tên. Không chép tay.
- Ngưỡng chỉ chọn trên validation, không bao giờ chỉnh bằng tập test.

## 9. Cài đặt (làm một lần)

1. Làm theo `CONTRIBUTING.md` mục "Chuẩn bị máy" (git, khóa SSH, ký số commit).
2. `git clone git@github.com:caduoiduianh/SQL-INJECTION-TOOLS-Simple.git` rồi `cd SQL-INJECTION-TOOLS-Simple`
3. `python -m venv .venv` rồi `source .venv/bin/activate.fish` (bash: `source .venv/bin/activate`)
4. `pip install -r requirements.txt ruff`
5. `set -gx PYTHONPATH src` (bash: `export PYTHONPATH=src`)
6. Chạy thử: `python -m pytest -q tests` phải xanh hết.
7. Dữ liệu train/val/test đã có sẵn trên `main`, chỉ cần giải nén: `xz -dkf data/processed/*.jsonl.xz`. Mã băm phải khớp `data/processed/manifest.json`. Chỉ ai cần dựng lại từ đầu mới phải lấy dữ liệu gốc và chạy lệnh trong `data/README.md`.

## 10. Các bước nộp một việc

1. `git switch main && git pull`
2. `git switch -c ten/viec` (ví dụ `cuong/giam-bao-nham`)
3. Sửa code, chạy `ruff check src app scripts tests` và `python -m pytest -q tests`
4. `git add <file>` rồi `git commit -m "fix(features): ..." -m "Refs: #9"`
5. `git push -u origin ten/viec`
6. Lên GitHub bấm "Compare & pull request", điền mẫu PR, dòng đầu ghi `Closes #9`, dán bảng số liệu trước/sau nếu đổi dữ liệu, đặc trưng hoặc mô hình.
7. Chờ CI xanh và Duy Anh duyệt. Có góp ý thì sửa trên cùng nhánh, commit tiếp, PR tự cập nhật.
