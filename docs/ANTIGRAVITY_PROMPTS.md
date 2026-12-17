# Prompt để giao việc cho Antigravity

Antigravity chạy trên máy bạn nên làm được những việc **cần internet, dữ liệu thật, chạy lâu, hoặc nhìn giao diện thật**.
Dán nguyên từng prompt vào Antigravity (mở đúng thư mục repo). Mỗi việc làm theo một issue, trên **nhánh riêng**; Antigravity chỉ đẩy nhánh, bạn tự mở PR và merge.

Phần mở đầu chung, dán kèm mọi prompt:

```
Bối cảnh: repo này là đồ án "Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng ML".
Đọc README.md, docs/TASKS.md và docs/WORKFLOW.md trước khi làm.
Ràng buộc: chỉ SQL Injection (loại request của kiểu tấn công khác); chỉ dùng đường dẫn, tham số, body (không dùng tên miền hay header);
chọn ngưỡng trên validation, không chỉnh bằng test; không commit dữ liệu thật hay file *.joblib; sửa mẫu regex ở src/sqli/patterns.py.
Máy: CachyOS, shell fish. Dùng môi trường ảo .venv (source .venv/bin/activate.fish), export PYTHONPATH=src. Chạy python -m pytest -q tests trước khi báo xong.
Quy trình (CONTRIBUTING.md): làm việc theo issue số <SỐ ISSUE>. Tạo nhánh từ main mới nhất, tên <loai>/<SỐ ISSUE>-<mo-ta-khong-dau>.
Commit dạng "<loai>(<pham-vi>): <viec da lam>", dòng cuối "Refs: #<SỐ ISSUE>", commit phải ký số (git đã cấu hình sẵn).
Không ghi tên công cụ AI hay dòng Co-Authored-By trong commit. Thêm file bằng tên cụ thể, không dùng git add .
Trước khi báo xong: ruff check src app scripts tests và python -m pytest -q phải xanh.
Chỉ đẩy nhánh lên GitHub, KHÔNG tự mở pull request và KHÔNG merge. Hỏi trước khi xóa file hay làm gì không thể hoàn tác.
Báo lại những gì đã chạy và kết quả thật, không bịa số liệu.
Nếu có file PROJECT_LOG.md ở gốc repo: đọc nó trước khi làm, ghi quyết định và vấn đề mới vào mục 6 và 7 (kèm ngày). File này chỉ để trên máy, KHÔNG bao giờ git add hay commit nó.
```

Thay `<SỐ ISSUE>` bằng số issue của việc đó trước khi dán.

---

## 1. Dữ liệu (Long)
```
Nhiệm vụ: dựng dữ liệu thật đủ 3 nguồn bằng khối sqlidata (đọc data/README.md trước).
1. Tải về data/raw/ (KHÔNG commit dữ liệu): CSIC 2010 (https://www.tic.itefi.csic.es/dataset/) vào data/raw/csic2010/;
   SR-BH 2020 (file data_capec_multilabel.csv) vào data/raw/srbh2020/;
   HttpParamsDataset: git clone https://github.com/Morzeux/HttpParamsDataset data/raw/HttpParamsDataset.
   Đọc điều khoản của từng nguồn, ghi link và giấy phép vào bảng trong data/README.md.
2. Chạy (PYTHONPATH=src): python -m sqlidata.build --csic-dir data/raw/csic2010 --httpparams data/raw/HttpParamsDataset/payload_full.csv --srbh data/raw/srbh2020/data_capec_multilabel.csv --hardneg 6000 --sqli-aug 2000 --out data/processed
   rồi python -m sqlidata.audit --dir data/processed. Gửi lại nguyên văn manifest.json và kết quả audit.
3. Lấy ngẫu nhiên 50 mẫu nhãn 1 và 50 mẫu nhãn 0 từ mỗi nguồn (csic2010, srbh2020, httpparams, hardneg), in phần đường dẫn, tham số, body, cookie đã giải mã ra results/kiem_tay_nhan.md để nhóm kiểm tay. Ghi những mẫu nghi nhãn sai.
4. Tải 1-2 danh sách payload SQLi công khai (SecLists, PayloadsAllTheThings) vào data/raw/payloads/*.txt (mỗi dòng một payload), ghi nguồn và giấy phép, rồi chạy python -m sqli.data external --payloads data/raw/payloads.
5. Chạy python -m sqli.train compare --data data/processed --modes A B AB và gửi lại bảng kết quả (có dòng theo từng nguồn).
Không sửa code trong src/ trừ khi gặp lỗi chặn; nếu sửa thì kèm kiểm thử và ghi rõ. Báo lại số liệu và mọi lỗi gặp phải.
```

## 2. Đặc trưng (Cường)
```
Nhiệm vụ: kiểm tra và cải thiện đặc trưng trên dữ liệu thật (cần data/processed/ đã có).
1. Chạy python -m sqli.train compare --data data/processed --modes A B AB --models xgb logreg
2. Lấy các request bị phân loại sai (dương tính giả và bỏ sót) trên tập validation, nhóm theo nguyên nhân.
3. Bổ sung hoặc sửa đặc trưng nhóm A trong src/sqli/features.py và mẫu trong src/sqli/patterns.py để xử lý các nhóm lỗi phổ biến. Mỗi thay đổi kèm kiểm thử trong tests/.
4. Thử vài cấu hình TF-IDF (ngram_range, max_features, min_df) trong build_features, ghi lại kết quả từng cấu hình (trên validation).
5. Đo thời gian trích xuất đặc trưng cho 1 request và cho 10.000 request.
6. Báo cáo: danh sách thay đổi, kết quả trước/sau trên validation, thời gian đo được.
```

## 3. So sánh thuật toán (Linh)
```
Nhiệm vụ: chạy thực nghiệm so sánh trên dữ liệu thật (cần data/processed/ đã có).
1. Chạy python -m sqli.train compare --data data/processed --modes A B AB và lưu results/compare.csv.
2. Với mỗi thuật toán, thử vài giá trị tham số quan trọng trên validation (không dùng test để chỉnh). Ghi lại mọi lần thử.
3. Chạy lại với 3 seed chia dữ liệu khác nhau, báo trung bình và độ lệch.
4. Nếu có data/processed/test_external.csv thì đánh giá thêm trên đó (compare tự làm).
5. Vẽ biểu đồ ROC và biểu đồ so sánh Recall tại FPR <= 2% giữa các thuật toán, lưu vào results/.
6. Kết luận: thuật toán nào đạt Recall >= 95%, F1 >= 0.95, FPR <= 2%, và so với baseline luật. Không bịa số liệu.
```

## 4. XGBoost và giao diện (Duy Anh)
```
Nhiệm vụ: huấn luyện mô hình chính thức và kiểm tra giao diện trên máy thật (cần data/processed/ đã có).
1. Chạy python -m sqli.train train-xgb --data data/processed --mode AB. Ghi lại báo cáo trên test và models/xgb_sqli.json.
2. Chạy streamlit run app/streamlit_app.py. Kiểm tra bằng mắt từng chức năng: dán request, các nút mẫu, tải file log, thanh ngưỡng, bảng kết quả, nút tải CSV.
3. Sửa lỗi giao diện hoặc lỗi môi trường phát hiện được (kèm kiểm thử nếu có thể).
4. Định lại mức cảnh báo (trung bình/cao, hằng số HIGH trong app/streamlit_app.py) dựa trên phân bố điểm thật trên validation.
5. Báo cáo: số liệu thật của mô hình, danh sách lỗi đã sửa, ảnh chụp màn hình nếu có.
```
