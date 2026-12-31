# Việc cần làm theo từng người

> Phân công ngày 23/12/2026. **Trạng thái mới nhất xem [CHECKLIST.md](CHECKLIST.md)**, vì một số việc đã đổi người làm.
> Hướng dẫn chi tiết từng bước nằm trong `docs/giao-viec/`: `00_Ke_hoach_tong.md` cho cả nhóm, `01`–`04` cho từng người. Trạng thái mới nhất xem trên issue của từng việc.

## Lịch

| Giai đoạn | Thời gian | Kết quả |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng 28/12, mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Kiểm thử đầu cuối, sửa lỗi, chốt số liệu, bản nháp báo cáo |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày, demo với thầy, nộp bản cuối 18/01 |

## Phân việc

| Người | Issue | Việc | Hạn | Chờ ai / Ai chờ |
|---|---|---|---|---|
| Cả nhóm | #4 | Chốt các câu hỏi về quy tắc gán nhãn (gồm câu hỏi backtick) | Xong 23/12 | Long cần để làm #5, #7 |
| Long | #5 | Kiểm tay nhãn: còn 50 mẫu "tấn công khác" của CSIC | 24/12 |  |
| Long | #6 | Xung đột nhãn SR-BH và meta_only_auc | Xong 23/12 (PR #42, #46) |  |
| Long | #7 | Tập vàng 300 mẫu gán tay | 29/12 | Linh chấm trên tập vàng 30/12 |
| Cường | #8 | So sánh đặc trưng A/B/AB, chọn cấu hình TF-IDF | 23/12 | Cường làm #9 trên cấu hình này |
| Duy Anh | #9 | Nhóm đặc trưng C và mẫu bổ sung cookie, JSON | Xong 25/12 | Đóng băng 28/12; Linh và Duy Anh chờ |
| Cường | #13 | Giao diện: ngưỡng từ 1%, ngưỡng đề xuất, tự nạp lại mô hình | Xong 21/12 (PR #30) | Duy Anh ghép mô hình cuối 31/12 |
| Linh | #11 | Bản 1: đọc hiểu bảng so sánh chạy lại ngày 18/12 | Xong 23/12 |  |
| Linh | #10 | Sửa cách chọn ngưỡng (val 2% nhưng test 5%) | 26/12 | Duy Anh dùng cho mô hình cuối |
| Linh | #11 | Bản cuối: so sánh nhiều seed, biểu đồ, kết luận chọn mô hình | 30/12 | Chờ đóng băng 28/12 và tập vàng 29/12 |
| Duy Anh |  | Gửi dữ liệu gốc; review PR mỗi ngày | 19/12, liên tục |  |
| Duy Anh |  | Dựng lại và đóng băng dữ liệu (#22) | 28/12 | Chờ #8, #9, #10 |
| Duy Anh | #12 | Mô hình cuối, chấm stress_v3 | 31/12 | Chờ #10, #11 |
| Duy Anh | #14 | Kiểm thử đầu cuối, tổng hợp số liệu | 01/01 – 10/01 | Cả nhóm sửa lỗi |

## Quy tắc chung

- Chỉ SQL Injection. Request của kiểu tấn công khác bị loại khỏi dữ liệu.
- Mô hình đọc đường dẫn, tham số, body và giá trị cookie; không dùng Host, User-Agent hay header khác.
- Ngưỡng chọn trên tập validation, KHÔNG bao giờ chỉnh bằng tập test.
- Mục tiêu MVP: Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2% trên tập test giữ riêng.
- Điểm gần 100% trên CSIC 2010 hay HttpParams là dấu hiệu cần nghi ngờ, không phải thành công.
- Mỗi việc một nhánh, PR ghi `Closes #<số>`, xem `CONTRIBUTING.md`.

## Lệnh dùng chung

```bash
export PYTHONPATH=src            # fish: set -gx PYTHONPATH src
python -m pytest -q tests
python -m sqlidata.build --csic-dir data/raw/csic2010 --httpparams data/raw/HttpParamsDataset/payload_full.csv \
    --srbh data/raw/srbh2020/data_capec_multilabel.csv --hardneg 6000 --sqli-aug 2000 --loc-srbh --out data/processed
python -m sqli.train compare --data data/processed --modes A B AB --out results/compare_$(git rev-parse --short HEAD).csv
python -m sqli.train train-xgb --data data/processed --mode ABC --tfidf compact --bo-sung   # cấu hình cuối; thêm --chi-val nếu chưa được chấm test
streamlit run app/streamlit_app.py
```
