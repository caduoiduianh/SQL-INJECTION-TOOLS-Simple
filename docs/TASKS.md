# Việc cần làm theo từng mảng

> Bản nháp phân công (chưa chốt cuối). Mỗi mảng có: **đã có sẵn** (code khởi đầu chạy được trên dữ liệu giả)
> và **cần làm** (việc còn lại, chủ yếu cần dữ liệu thật). Deadline cả dự án: **18/01/2027**.

Quy tắc chung:
- Chỉ SQL Injection. Request của kiểu tấn công khác bị loại khỏi dữ liệu.
- Chỉ dùng đường dẫn, tham số, body. KHÔNG dùng tên miền hay header để phân loại.
- Ngưỡng chọn trên tập validation, KHÔNG bao giờ chỉnh bằng tập test.
- Mục tiêu MVP: Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2% trên tập test giữ riêng.
- Điểm gần 100% trên CSIC 2010 là dấu hiệu cần nghi ngờ, không phải thành công. Phải kiểm tra thêm trên tập test từ nguồn khác.

Lệnh dùng chung (sau khi cài theo README):
```bash
export PYTHONPATH=src
python -m pytest -q tests
python -m sqlidata.build --csic-dir data/raw/csic2010 --hardneg 6000 --sqli-aug 2000 --out data/processed   # xem data/README.md
python -m sqli.train compare --data data/processed --modes A B AB
python -m sqli.train train-xgb --data data/processed --mode AB
streamlit run app/streamlit_app.py
```

---

## Mảng 1. Dữ liệu — Long (giai đoạn 1: 17–28/12/2026; rồi giai đoạn 2)

**Mục tiêu:** có `data/processed/{train,val,test}.jsonl` sạch, chỉ SQLi, không trùng, chia 60/20/20 theo cụm (đã chốt 17/12/2026, theo khối dữ liệu của Long).

**Đã có:** khối `src/sqlidata/` của Long (adapter CSIC 2010, SR-BH 2020, HttpParams; xóa dấu vân tay nguồn; loại trùng gần đúng;
chia theo cụm; kiểm tra rò rỉ), nguồn tự sinh `hardneg`, tài liệu `docs/du-lieu/`, `data/README.md`.
Bộ đọc CSIC đã kiểm trên file thật (khớp số lượng). Luật gán nhãn đã sửa để bắt `'OR'a='a` và cú dò `'INJECTED_PARAM`.

**Cần làm:**
- [ ] Ghi link và giấy phép của từng nguồn vào `data/README.md`.
- [ ] Chạy `sqlidata.build` đủ 3 nguồn + `--hardneg 6000 --sqli-aug 2000`, chạy `sqlidata.audit`; gửi `manifest.json` và kết quả audit.
- [ ] **Kiểm tay** 50 mẫu nhãn 1 và 50 mẫu nhãn 0 mỗi nguồn; ghi tỷ lệ nhãn sai.
- [ ] Chốt 3 câu hỏi còn mở trong `docs/du-lieu/quy_tac_gan_nhan.md` mục 5 (cùng Cường và Duy Anh).
- [ ] Xem xét xung đột nhãn của SR-BH (khoảng 6.000 mẫu) và các cặp gần trùng nằm khác tập (báo cáo R1-DATA-03A).
- [ ] (Giai đoạn 2) Tập test nguồn khác: `python -m sqli.data external --payloads data/raw/payloads`.
- [ ] (Giai đoạn 2) Tập vàng khoảng 1.000 mẫu gán tay, bộ payload làm rối.

**Xong khi:** có 3 file jsonl đủ 3 nguồn, báo cáo số liệu theo nguồn, đã kiểm tay nhãn, audit không báo rò rỉ.

---

## Mảng 2. Đặc trưng — Cường (giai đoạn 1: 17–28/12/2026; rồi giai đoạn 3: giao diện)

**Mục tiêu (mục tiêu a):** trích xuất đặc trưng nhóm A (thủ công) và nhóm B (TF-IDF n-gram ký tự).

**Đã có:** `src/sqli/preprocess.py` (tách request, giải mã nhiều lớp, chuẩn hóa), `src/sqli/patterns.py`,
`src/sqli/features.py` (16 đặc trưng nhóm A, TF-IDF nhóm B, chế độ A / B / AB), kiểm thử.

**Cần làm:**
- [ ] Chạy trên dữ liệu thật; xem các request bị đánh giá sai, bổ sung hoặc sửa đặc trưng nhóm A trong `features.py` / `patterns.py`.
- [ ] Thử các cấu hình TF-IDF (khoảng n-gram, `max_features`, `min_df`) và ghi lại cái nào tốt hơn.
- [ ] Kiểm tra tốc độ trích xuất; đảm bảo giao diện phản hồi đủ nhanh.
- [ ] Dùng `explain.py` để chắc phần tô sáng đúng với các dấu hiệu thật.
- [ ] Viết thêm kiểm thử cho các trường hợp khó (mã hóa 3–4 lớp, comment lồng, dấu nháy hợp lệ như O'Brien).
- [ ] (Giai đoạn 3) Hoàn thiện giao diện `app/streamlit_app.py` cùng Duy Anh.

**Xong khi:** có danh sách đặc trưng chốt kèm giải thích, chạy được trên dữ liệu thật, kiểm thử xanh.

---

## Mảng 3. Baseline và 3 thuật toán so sánh — Linh (giai đoạn 2: 29/12/2026–08/01/2027)

**Mục tiêu (mục tiêu c):** bảng so sánh công bằng giữa baseline luật, Logistic Regression, Linear SVM, Random Forest và XGBoost.

**Đã có:** `src/sqli/baseline.py` (luật cứng), `src/sqli/models.py` (4 thuật toán), `src/sqli/evaluate.py`
(Recall, F1, FPR, ROC-AUC, Recall tại FPR ≤ 2%), `src/sqli/train.py compare` (chạy tất cả, ghi `results/compare.csv`).

**Cần làm:**
- [ ] Chạy `compare` trên dữ liệu thật, cả 3 cấu hình đặc trưng (A, B, AB).
- [ ] Chỉnh nhẹ tham số trên **validation** (không đụng test). Ghi lại các lần thử.
- [ ] Chạy lại với vài cách chia khác nhau (đổi seed) để chắc điểm không phải do may mắn.
- [ ] Xem kết quả trên `test_external` (nếu có) và trên payload làm rối.
- [ ] Vẽ biểu đồ (ROC, so sánh Recall tại FPR ≤ 2%) và điền bảng kết quả cho báo cáo.
- [ ] Kết luận: thuật toán nào đạt ngưỡng MVP, lý do chọn.

**Xong khi:** có `results/compare.csv`, biểu đồ, bảng so sánh và đoạn kết luận chọn mô hình.

---

## Mảng 4. XGBoost và giao diện — Duy Anh (giai đoạn 2–3: 29/12/2026–14/01/2027)

**Mục tiêu (mục tiêu b, d):** mô hình XGBoost chính thức và công cụ demo.

**Đã có:** `train.py train-xgb` (huấn luyện, chọn ngưỡng trên validation theo FPR ≤ 2%, lưu `models/xgb_sqli.joblib`),
`src/sqli/model_io.py`, `app/streamlit_app.py` với 5 chức năng đã chốt: dán request, tải file log,
mẫu có sẵn, kết quả cảnh báo (nhãn, % nghi ngờ, mức, đoạn đáng ngờ, dấu hiệu), thanh chỉnh ngưỡng.
Chưa có mô hình thì app dùng baseline luật và hiện cảnh báo rõ.

**Cần làm:**
- [ ] Huấn luyện XGBoost trên dữ liệu thật; theo dõi validation để tránh học thuộc lòng.
- [ ] Định lại mức cảnh báo (trung bình / cao) theo điểm số thật (hiện tạm đặt cao ≥ 75%).
- [ ] Chạy app trên CachyOS, kiểm tra từng chức năng bằng mắt, sửa lỗi giao diện.
- [ ] Làm thêm nếu còn thời gian: điền form theo từng phần của request; lịch sử trong phiên.
- [ ] Điều phối: gộp code các mảng, đảm bảo kiểm thử xanh trước khi gộp.

**Xong khi:** `streamlit run app/streamlit_app.py` chạy đủ chức năng 1–5 với mô hình thật.

---

## Giai đoạn 4 (15–17/01/2027): cả nhóm
- [ ] Kiểm thử đầu cuối: từ file dữ liệu thô đến cảnh báo trên giao diện.
- [ ] Mỗi người viết phần báo cáo của mình (dữ liệu, đặc trưng, so sánh thuật toán, mô hình và giao diện).
- [ ] Ghi kết quả cuối và bài học vào báo cáo.
