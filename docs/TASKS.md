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
python -m sqli.data prepare --raw data/raw --out data/processed
python -m sqli.train compare --data data/processed --modes A B AB
python -m sqli.train train-xgb --data data/processed --mode AB
streamlit run app/streamlit_app.py
```

---

## Mảng 1. Dữ liệu — Long (giai đoạn 1: 17–28/12/2026; rồi giai đoạn 2)

**Mục tiêu:** có `data/processed/{train,val,test}.csv` sạch, chỉ SQLi, không trùng, chia 70/15/15.

**Đã có:** `src/sqli/data.py` (đọc CSIC và payload, lọc SQLi bằng luật, loại trùng, chia stratified),
`data/README.md` (cách đặt file), dữ liệu giả `data/sample/`.

**Cần làm:**
- [ ] Tải CSIC 2010 từ trang chính thức, đọc điều khoản, ghi link và giấy phép vào `data/README.md`.
- [ ] Tải 1–2 danh sách payload SQLi công khai, ghi nguồn và giấy phép.
- [ ] Chạy `sqli.data prepare`; **đối chiếu số request đọc ra với số liệu của CSIC** (≈36.000 bình thường, >25.000 bất thường). Lệch nhiều thì sửa `split_requests`.
- [ ] **Kiểm tay** vài chục mẫu bị giữ và bị loại ở nhóm "bất thường"; chỉnh `looks_like_sqli` nếu sai.
- [ ] Báo cáo: số request mỗi nhóm trước/sau lọc, số bị loại trùng, tỷ lệ lớp.
- [ ] (Giai đoạn 2) Tạo `data/external/test_external.csv` từ nguồn khác (payload dành riêng hoặc dữ liệu lab DVWA + sqlmap, kèm request bình thường). Đặt vào `data/processed/test_external.csv` để `compare` tự đánh giá thêm.
- [ ] (Giai đoạn 2) Tạo bộ payload làm rối (comment chèn giữa từ khóa, mã hóa nhiều lớp, đổi hoa thường) để thử độ bền.

**Xong khi:** 3 file csv có mặt, báo cáo số liệu, đã kiểm tay nhãn, không có request trùng giữa các tập.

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
- [ ] Ghi kết quả cuối và bài học vào `sandbox/R4/PROJECT_LOG.md`.
