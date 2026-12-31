# Khung báo cáo tổng kết đề tài

> **Đề tài:** Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning  
> **Lưu ý:** Đây là **khung sườn (outline)**, chưa viết nội dung chi tiết. Các file số liệu trỏ tới nằm trong thư mục `results/` trên nhánh `main` (quyết định #22).  
> **Từ 22/12/2026 dữ liệu đã đổi** (quyết định #26). Bảng cuối lấy số chạy trên dữ liệu mới. `compare_5b703f7.*`, `xgb_AB_17-12_1232.json`, `stress_v2.md` chỉ dùng để so trước và sau; xem `results/loc_srbh_6780a54.md`.

> **Số chính thức từ 31/12/2026:** `results/ket_qua_cuoi_6f9ad1e.md`. Cách đọc và viết kết luận: `results/phan_tich_ket_qua_cuoi_6f9ad1e.md`. So sánh mô hình và đặc trưng: `results/so_sanh_mo_hinh_e50918d.md`. Chỗ nào bên dưới trỏ tới file cũ hơn thì ưu tiên ba file này.

---

## 1. Mở đầu
- **Người viết:** Duy Anh
- **Ý chính:**
  - Đặt vấn đề: tính cấp thiết của việc phát hiện tấn công SQL Injection (SQLi) trên lưu lượng HTTP request và hạn chế của bộ lọc luật tĩnh (dễ bị lách bằng mã hóa/obfuscation hoặc gây báo nhầm).
  - Mục tiêu đề tài (4 mục tiêu a–d) và 2 sản phẩm dự kiến của MVP.
  - Phạm vi đề tài: phân loại nhị phân (0 = bình thường, 1 = có dấu hiệu SQLi); **chỉ xử lý SQL Injection** (loại bỏ XSS và các kiểu tấn công khác); chỉ phân tích đường dẫn, tham số, body và giá trị Cookie.
  - Tiêu chí đánh giá MVP đã chốt: `Recall ≥ 95%`, `F1 ≥ 0,95`, `FPR ≤ 2%` trên tập test giữ riêng.
- **Số liệu / bảng / hình cần có:**
  - Bảng đối chiếu mục tiêu a–d & sản phẩm (1)–(2) với các phần của hệ thống (tham chiếu `README.md`).
  - Sơ đồ kiến trúc tổng quan pipeline (thu thập/làm sạch → trích xuất đặc trưng → huấn luyện/chọn ngưỡng → giao diện cảnh báo).

---

## 2. Cơ sở lý thuyết
- **Người viết:** Duy Anh (tổng hợp), Linh (metric & thuật toán), Cường (tiền xử lý HTTP & TF-IDF)
- **Ý chính:**
  - Tổng quan về lỗ hổng SQL Injection trong HTTP request (các nhóm tấn công: tautology, union-based, error-based, boolean-blind, time-blind, stacked queries, probe, obfuscation).
  - Cơ sở tiền xử lý HTTP request: tách thành phần (method, path, query, body, Cookie), giải mã URL nhiều lớp, chuẩn hóa comment `/**/` và chữ hoa/thường.
  - Các thuật toán học máy sử dụng và đối chiếu: Logistic Regression, Linear SVM, Random Forest, XGBoost và baseline luật cứng.
  - Cơ sở chọn thước đo đánh giá cho bài toán mất cân bằng và an toàn thông tin: Precision, Recall, F1, FPR, ROC-AUC, Recall tại `FPR ≤ 2%`, nguyên tắc chọn ngưỡng trên tập validation.
- **Số liệu / bảng / hình cần có:**
  - Bảng tổng hợp các kỹ thuật SQLi và dấu hiệu nhận diện tương ứng.
  - Bảng định nghĩa công thức các metric đánh giá (`src/sqli/evaluate.py`).
  - _(Chưa dùng số liệu thực nghiệm ở mục này; chỉ nêu cơ sở phương pháp.)_

---

## 3. Dữ liệu
- **Người viết:** Long
- **Ý chính:**
  - Quy tắc gán nhãn nhị phân (0/1/-1), phép thử cốt lõi và 3 ca biên (payload dò tìm, SQL sai cú pháp, văn bản lành tính chứa từ khóa SQL).
  - Tổng hợp các nguồn dữ liệu: CSIC 2010, SR-BH 2020 (`data_capec_multilabel.csv`), HttpParamsDataset, `hardneg` (mẫu bình thường khó tự sinh), `sqli_aug` (payload dò tìm bổ sung), và tập nguồn khác từ SecLists / PayloadsAllTheThings.
  - Quy trình làm sạch và chống rò rỉ dữ liệu (`sqlidata`): xóa dấu vân tay nguồn (Host, User-Agent, session cookie), loại trùng chính xác và gần đúng bằng MinHash, chia 60/20/20 theo cụm (`group_id`).
  - Kiểm định chất lượng dữ liệu (`sqlidata.audit`): kiểm tra rò rỉ cụm, tương quan nguồn–nhãn (`source-only AUC`), và tương quan khuôn request (`meta-only AUC`).
- **Số liệu / bảng / hình cần có:**
  - Bảng thống kê số lượng mẫu theo từng nguồn trước/sau loại trùng, tỷ lệ nhãn và kích thước `train / val / test` (lấy từ `data/processed/manifest.json`).
  - Kết quả kiểm tra rò rỉ `sqlidata.audit` và phân tích chất lượng/xung đột nhãn (tham chiếu `docs/du-lieu/data_card.md`, `docs/du-lieu/R1-DATA-02.md`, `docs/du-lieu/R1-DATA-03A.md`).
  - Đối chiếu tập `external` mới và cũ sau khi sửa đọc đệ quy và lọc cú pháp SQL (lấy từ `results/external_moi_vs_cu.md`).
  - Biểu đồ phân bố nhãn theo nguồn và kích thước cụm sau MinHash.

---

## 4. Đặc trưng (Mục tiêu a)
- **Người viết:** Cường
- **Ý chính:**
  - Phạm vi trích xuất đặc trưng: chỉ sử dụng đường dẫn, tham số query, body và giá trị Cookie; loại bỏ tên miền và các header dễ lộ nguồn.
  - Chuẩn hóa đầu vào (`src/sqli/preprocess.py`): giải mã URL tối đa 4 lớp, tách biến thể `n1` (thay `/**/` bằng khoảng trắng) và `n2` (xóa `/**/` để nối liền từ khóa bị chẻ).
  - Đặc trưng nhóm A (16 đặc trưng thủ công trong `src/sqli/features.py`): độ dài, mật độ ký tự đặc biệt, đếm từ khóa SQL mạnh/yếu, số lớp URL-encoding, phát hiện mẫu regex (`tautology`, `union_select`, `time`, `stacked`, `info_schema`, `quote_comment`, `comment`, `obf_comment`, `hex`).
  - Đặc trưng nhóm B (TF-IDF char n-gram) và 3 cấu hình thử nghiệm (`A`, `B`, `AB`).
  - Đặc trưng nhóm C (loại từ nối 2–3) và mẫu bổ sung cookie, JSON: nhóm tự đề xuất, là cấu hình cuối `ABC` (lấy từ `docs/dac-trung.md`, `results/thu_nhom_c_025daeb.csv`, `results/thu_nhom_c_chot_025daeb.csv`).
- **Số liệu / bảng / hình cần có:**
  - Bảng mô tả 16 đặc trưng nhóm A và cấu hình TF-IDF nhóm B.
  - Bảng/biểu đồ so sánh hiệu năng giữa 3 cấu hình đặc trưng `A`, `B`, `AB` (lấy từ `results/compare_5b703f7.csv` và `results/compare_cu_17-12_1114.csv`).
  - Hình minh họa quá trình chuẩn hóa chuỗi bị làm rối nhiều lớp.

---

## 5. Mô hình và so sánh (Mục tiêu b, c)
- **Người viết:** Linh (so sánh thuật toán), Duy Anh (mô hình cuối)
- **Ý chính:**
  - Thiết lập thí nghiệm công bằng: cùng tập train/val/test, chọn ngưỡng trên validation theo `FPR ≤ 2%`, áp dụng cố định lên tập test.
  - So sánh 5 phương pháp: `baseline-luật`, `logreg`, `linsvm`, `rf`, `xgb` trên cả 3 cấu hình `A`, `B`, `AB`.
  - Phân tích kết quả tách theo từng nguồn (`test:csic2010`, `test:httpparams`, `test:srbh2020`, `test:hardneg`), tập ngoài (`external`) và tập vàng (300 mẫu gán tay, issue #7) để tránh ảo giác điểm cao trên CSIC 2010.
  - Kết luận lựa chọn mô hình cuối: mô hình được chọn theo kết luận issue #11, ngưỡng chọn trên validation và đối chiếu với tiêu chí MVP.
- **Số liệu / bảng / hình cần có:**
  - Bảng so sánh 5 mô hình × 3 cấu hình (`A`, `B`, `AB`) trên `test`, các `test:<nguồn>` và `external` (lấy từ `results/compare_5b703f7.csv`).
  - Bảng kết quả trên tập vàng (300 mẫu gán tay, issue #7) (nguồn: file Linh tạo ở #11).
  - Kết quả mô hình cuối cùng của mô hình được chọn theo kết luận issue #11 (lấy từ file Linh tạo ở #11 và `results/xgb_AB_17-12_1232.json`).
  - Biểu đồ ROC / PR-AUC và biểu đồ so sánh `Recall` & `FPR` giữa các thuật toán theo từng nguồn.

---

## 6. Công cụ thử nghiệm và cảnh báo (Mục tiêu d)
- **Người viết:** Cường, Duy Anh
- **Ý chính:**
  - Kiến trúc ứng dụng web demo (`app/streamlit_app.py`) gọi mô hình được chọn theo kết luận issue #11 qua `src/sqli/model_io.py` (tự động fallback về `baseline-luật` và cảnh báo nếu chưa có file `.joblib`).
  - 5 chức năng bắt buộc của MVP: dán request thô, tải file log nhiều request (`split_requests`), nút chèn mẫu có sẵn, hiển thị kết quả cảnh báo (nhãn, % nghi ngờ, mức trung bình/cao, thanh chỉnh ngưỡng), và tô sáng đoạn đáng ngờ (`src/sqli/explain.py`).
  - Kiểm thử cài đặt và chạy đầu cuối từ bản clone mới theo `README.md` và `data/README.md`.
- **Số liệu / bảng / hình cần có:**
  - Ảnh chụp màn hình giao diện Streamlit (chức năng kiểm tra 1 request, tải file log, tô sáng dấu hiệu).
  - Bảng kết quả và thời gian chạy kiểm thử cài đặt từ đầu (lấy từ `results/fresh_setup_report.md`).

---

## 7. Thực nghiệm và đánh giá
- **Người viết:** Duy Anh (tổng hợp), Linh (phân tích lỗi & đối chiếu)
- **Ý chính:**
  - Đánh giá trên tập kiểm thử độc lập `external` và tập vàng (300 mẫu gán tay, issue #7); so sánh trước/sau khi bổ sung `SR-BH 2020`, `hardneg`, `sqli_aug`.
  - Kiểm thử độ bền quy mô lớn 100.000 request (`stress_v1` và `stress_v2` trên 3 web giả tiếng Việt với nhiều vị trí chèn, 5 kiểu mã hóa, 2 kiểu tiền tố và 6 nhóm benign khó).
  - Phân tích tiến bộ từ `stress_v1` sang `stress_v2` (có và không gồm nhóm `ma_sql_hop_le`) theo từng nhóm payload, vị trí HTTP, kiểu mã hóa và nhóm benign khó.
  - Phân tích các ca bỏ sót (false negative) và báo nhầm (false positive) tiêu biểu để rút ra hướng cải thiện.
- **Số liệu / bảng / hình cần có:**
  - Bảng so sánh kết quả `external` trước và sau khi bổ sung dữ liệu (lấy từ `results/compare_cu_17-12_1114.csv`, `results/compare_5b703f7.csv` và `results/external_moi_vs_cu.md`).
  - Bảng kết quả trên tập vàng (300 mẫu gán tay, issue #7) (nguồn: file Linh tạo ở #11).
  - Bảng tổng hợp `stress_v1` và `stress_v2`, bảng so sánh `v1 vs v2` (có/không gồm `ma_sql_hop_le`, theo `nhom_payload`, `vi_tri`, `ma_hoa`, `tien_to`, và FPR từng nhóm nhãn 0) (lấy từ `results/stress_v1.md` và `results/stress_v2.md`).
  - Bảng trích dẫn các ca bỏ sót và báo nhầm điển hình (lấy từ mục Top 20 trong `results/stress_v1.md` và `results/stress_v2.md`).

---

## 8. Giới hạn
- **Người viết:** Duy Anh, Long, Cường
- **Ý chính:**
  - **Code SQL hợp lệ do người dùng gửi (`ma_sql_hop_le`):** câu truy vấn SQL hoàn chỉnh trong bài tập/hỏi đáp không chứa ngữ cảnh ứng dụng nên có FPR cao; cần tách riêng khi báo cáo.
  - **Phạm vi vùng phân tích:** chỉ kiểm tra đường dẫn, tham số, body và giá trị Cookie; chưa phát hiện SQLi nằm trong các header khác (`User-Agent`, `Referer`...).
  - **Giới hạn dữ liệu & khuôn mẫu:** cảnh báo `meta-only AUC` 0,650 (bộ trường cũ) và 0,820 (bộ trường đầy đủ) trên dữ liệu sau lọc (issue #6) cho thấy khuôn HTTP giữa các nguồn còn khác nhau; tập `external` trước đây không tái tạo được từ lệnh tài liệu (issue #18, đã sửa ở PR #21); nhóm `ky_hieu` chứa ký tự `; -- '` dày đặc và một số payload ngắn trong `Cookie` vẫn còn tỷ lệ nhầm/sót.
  - **Giới hạn triển khai:** hệ thống dừng ở công cụ thử nghiệm offline (không phải WAF inline).
- **Số liệu / bảng / hình cần có:**
  - Số liệu FPR riêng của nhóm `ma_sql_hop_le`, `ky_hieu` và `ten_dau_nhay` (lấy từ `results/thu_nhom_c_chot_025daeb.csv`; `stress_v1.md` và `stress_v2.md` là mô hình cũ). Nêu rõ thiếu ngữ cảnh: mô hình không biết giá trị nằm ở ô mật khẩu hay ô tìm kiếm.
  - Số liệu `meta-only AUC` trước và sau lọc (lấy từ `docs/du-lieu/R1-SRBH-xung-dot.md`) và đối chiếu tập `external` cũ/mới (issue #18, PR #21, lấy từ `results/external_moi_vs_cu.md` và `results/fresh_setup_report.md`).

---

## 9. Kết luận
- **Người viết:** Duy Anh (tổng hợp), cả nhóm góp ý
- **Ý chính:**
  - Tổng kết mức độ hoàn thành 4 mục tiêu (a–d) và 2 sản phẩm MVP so với kế hoạch đề ra.
  - Đánh giá hiệu quả của mô hình được chọn theo kết luận issue #11 trên tập test đa nguồn, tập vàng (300 mẫu gán tay, issue #7) và các bài kiểm thử độc lập/độ bền 100k.
  - Bài học kinh nghiệm về làm sạch dữ liệu, tránh học vẹt theo nguồn (`CSIC 2010`), và giá trị của kiểm thử độc lập (`external`, `stress`).
  - Hướng phát triển tiếp theo (mở rộng tập vàng gán tay sau mốc 300 mẫu ở issue #7, tinh chỉnh phân biệt code SQL hợp lệ, tối ưu hóa đặc trưng/ngưỡng cho FPR ≤ 2%).
- **Số liệu / bảng / hình cần có:**
  - Bảng tổng kết đối chiếu tiêu chí MVP (`Recall ≥ 95%`, `F1 ≥ 0,95`, `FPR ≤ 2%`) với kết quả thực tế của mô hình được chọn theo kết luận issue #11 (lấy từ file Linh tạo ở #11, `results/compare_5b703f7.csv` và `results/stress_v2.md`).
