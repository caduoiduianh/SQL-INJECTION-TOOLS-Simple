# GIAO VIỆC: LINH

Đề tài: Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning · Cập nhật 18/12/2026

**Mảng:** Baseline và so sánh thuật toán · **GitHub:** Ma1Linh

## 1. Vai trò

Linh phụ trách mục tiêu c của đề tài: thực nghiệm, so sánh các thuật toán và chọn mô hình. Hội đồng sẽ hỏi kỹ nhất phần này: so sánh có công bằng không, kết quả có ổn định không, vì sao chọn mô hình đó.

## 2. Đọc trước

- `src/sqli/baseline.py` (bộ luật cứng)
- `src/sqli/models.py` (4 thuật toán)
- `src/sqli/evaluate.py` (cách tính metric, chọn ngưỡng)
- `src/sqli/train.py` (lệnh compare, train-xgb)
- `results/compare_<mã>.csv` (bảng chạy lại ngày 18/12)

## 3. Lịch chung

| Giai đoạn | Thời gian | Kết quả phải có |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng (28/12), mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Sau 31/12 không thêm tính năng mới |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Chạy thử toàn bộ từ dữ liệu thô đến cảnh báo trên app, sửa lỗi, chốt số liệu, bản nháp báo cáo đủ các phần |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày và demo với thầy, sửa theo góp ý, nộp bản cuối ngày 18/01 |

## 4. Việc giai đoạn 1 (đến 31/12)

| # | Issue | Việc | Hạn |
|---|---|---|---|
| 1 | #11 (bản 1) | Nắm bảng so sánh hiện tại | 22/12/2026 |
| 2 | #10 | Sửa cách chọn ngưỡng | 26/12/2026 |
| 3 | #11 (bản cuối) | Bảng so sánh cuối và chọn mô hình | 30/12/2026 |

### Việc 1. Nắm bảng so sánh hiện tại · #11 (bản 1) · hạn 22/12/2026

#### Vì sao phải làm

Bảng so sánh cũ chạy trên dữ liệu cũ nên đã bỏ. Ngày 18/12 Duy Anh chạy lại trên dữ liệu hiện tại. Linh cần hiểu bảng này trước khi sửa hay chạy thêm.

#### Cần biết

Mỗi dòng là một (thuật toán, cấu hình đặc trưng, tập chấm). `test` là cả tập test; `test:<nguồn>` là test tách theo nguồn; `external` là payload công khai mô hình chưa thấy. `recall_at_fpr` là số tham khảo: ngưỡng được chọn lại trên chính tập đang chấm, không dùng để chọn mô hình. Nguồn chỉ có một nhãn (hardneg) thì chỉ cột FPR có nghĩa.

#### Các bước

1. Mở `results/compare_5b703f7.csv` trên `main` (chạy 18/12, dữ liệu trước khi lọc SR-BH).
2. Đọc `evaluate.py`, `train.py` hàm `compare`: ngưỡng chọn thế nào (`best_threshold_at_fpr` trên val).
3. Mở bảng bằng LibreOffice hoặc pandas, lọc theo `split`.
4. Viết 5 nhận xét chính vào issue #11, ví dụ: thuật toán nào tốt nhất trên test, trên external; khoảng cách giữa test và external; nguồn nào quá dễ; baseline kém ở đâu.

| Mục | Nội dung |
|---|---|
| Nộp | Bình luận trong #11. |
| Xong khi | Có 5 nhận xét, Duy Anh xác nhận hiểu đúng. |
| Chờ ai | Không |
| Ai chờ mình | Không |

### Việc 2. Sửa cách chọn ngưỡng · #10 · hạn 26/12/2026

#### Vì sao phải làm

Ngưỡng chọn trên validation cho FPR 2%, nhưng lên tập test thành 3–5%. Nghĩa là con số hứa trên đề luyện không giữ được khi thi. Chia theo cụm làm validation và test khác độ khó.

#### Cần biết

Nguyên tắc bất di bất dịch: chỉ dùng validation để chọn ngưỡng. Được phép: chọn ngưỡng chặt hơn (ví dụ FPR 1% trên val), chọn ngưỡng theo từng nguồn rồi lấy ngưỡng an toàn nhất, gộp nhiều lần chia (cross-validation) để ngưỡng ổn định hơn, hoặc hiệu chỉnh xác suất (calibration) trên validation. Tập test chỉ chấm **một lần ở cuối**, sau khi đã chốt cách chọn ngưỡng trên validation; không dùng test để so các cách. Số `recall_at_fpr` trên test (0,998) chọn ngưỡng trên chính tập test nên chỉ để tham khảo, không phải bằng chứng rằng sửa ngưỡng sẽ đạt FPR ≤ 2%.

#### Các bước

1. Đo **trên validation**: FPR ở ngưỡng đang chọn, tách theo nguồn. Chia validation thành nhiều phần theo `group_id`, chọn ngưỡng trên các phần này rồi đo FPR trên phần còn lại, xem FPR dao động bao nhiêu.
2. Thử 2–3 cách chọn ngưỡng ở trên bằng cách chia đó; với mỗi cách ghi FPR (trung bình, cao nhất) và recall **trên validation**. Chưa chấm test.
3. Chốt một cách dựa trên validation (giữ FPR ≤ 2% ổn định nhất, recall ≥ 0,95), ghi lý do. Sửa `evaluate.py` hoặc `train.py`, kèm test. Chấm tập test **một lần** sau khi đóng băng 28/12 và báo đúng số ra được, kể cả khi FPR vẫn trên 2%.
4. Mở PR, dán bảng các cách chọn ngưỡng trên validation.

| Mục | Nội dung |
|---|---|
| Nộp | Code + bảng FPR và recall trên validation của các cách chọn ngưỡng. |
| Xong khi | PR đã merge. |
| Chờ ai | Không |
| Ai chờ mình | Duy Anh dùng cho mô hình cuối |

### Việc 3. Bảng so sánh cuối và chọn mô hình · #11 (bản cuối) · hạn 30/12/2026

#### Vì sao phải làm

Đây là kết quả chính của mục tiêu c: so sánh công bằng giữa baseline luật và 4 thuật toán, chọn mô hình cho công cụ.

#### Cần biết

Tiêu chí chọn đã chốt (quyết định #24, đổi ngày 22/12): recall ≥ 99% và FPR ≤ 2% trên **validation**, trong số đó lấy FPR thấp nhất. Khi viết kết luận, ghi rõ tiêu chí đã đổi sau khi xem kết quả validation của #8. Lưu ý từ lần chạy cũ: Logistic Regression B báo nhầm ít hơn XGBoost trên tập external và dễ giải thích hơn; cần so kỹ hai cái này trên dữ liệu mới.

#### Các bước

1. Chờ Duy Anh báo đóng băng dữ liệu (28/12), dựng lại dữ liệu theo đúng mã commit đó.
2. Chạy hai bảng, mỗi bảng 5 seed (3 nếu trễ): `compare --tfidf compact --modes A B AB` và `compare --tfidf compact --modes ABC --bo-sung` (cấu hình cuối, quyết định #27). Chạy thử thì thêm `--chi-val` để không chấm test; thêm tham số seed vào `train.py` nếu chưa có. Sửa luôn cảnh báo liblinear (scikit-learn mới) và ConvergenceWarning trong `models.py`.
3. Tính trung bình và độ lệch chuẩn từng metric; lưu `results/compare_final_<mã commit>.csv`.
4. Chấm thêm trên tập vàng của Long (29/12) và tập external.
5. Vẽ 2 biểu đồ: ROC chung các mô hình; cột recall và FPR tại ngưỡng chọn trên validation (không dùng `recall_at_fpr`).
6. Viết đoạn kết luận (nửa trang): chọn mô hình nào, vì sao, mô hình nào suýt được chọn.
7. Mở PR, `Closes #11`. Nhóm chốt quyết định #17 (mô hình cho công cụ).

| Mục | Nội dung |
|---|---|
| Nộp | Bảng cuối, 2 biểu đồ, đoạn kết luận. |
| Xong khi | PR đã merge, nhóm chốt mô hình. |
| Chờ ai | Đóng băng dữ liệu 28/12; tập vàng 29/12; cấu hình đặc trưng #8 |
| Ai chờ mình | Duy Anh train mô hình cuối (31/12) |

## 5. Giai đoạn 2 (01/01 – 10/01): kiểm thử và sửa lỗi

- Chạy lại số trên mô hình cuối nếu có sửa lỗi.
- Hoàn thiện biểu đồ, bảng cho báo cáo.
- Viết phần **Thực nghiệm và so sánh** của báo cáo.

## 6. Giai đoạn 3 (11/01 – 18/01): nghiệm thu

- Trình bày bảng so sánh và lý do chọn mô hình (khoảng 5 phút).
- Chuẩn bị trả lời: kết quả có ổn định qua các seed không? Vì sao không chọn mô hình khác? So với luật cứng thì hơn bao nhiêu?

## 7. Lưu ý riêng

- Trước 21/12 phải chạy được code và `pytest` trên máy. Vướng cài đặt thì nhắn Duy Anh ngay.
- Mọi con số lấy từ file trong `results/` có mã commit, không chép tay. Không bao giờ nhìn tập test để chỉnh.
- Lệnh compare với XGBoost B, AB chạy khoảng 10 phút mỗi lần; 5 seed mất vài tiếng, nên chạy qua đêm.

## 8. Quy tắc làm việc

- Mỗi việc làm trên một nhánh riêng, tên dạng `ten/viec`, ví dụ `long/kiem-tay-nhan`. Không đẩy thẳng lên main.
- Mở PR, dòng đầu phần mô tả ghi `Closes #<số issue>`. Chờ CI xanh, trưởng nhóm duyệt, merge bằng **Squash and merge**.
- "Xong" là có cái cho người khác xem được: PR đã merge, file kết quả, hoặc chạy được. "Đang làm" không tính.
- Vướng quá 1 ngày thì nhắn nhóm ngay, kể cả khi chỉ là chưa cài được môi trường.
- Không commit dữ liệu (`data/raw`, `data/processed`, `data/stress`), file mô hình (`*.joblib`), `PROJECT_LOG.md`, bí mật.
- Số liệu đưa vào báo cáo chỉ lấy từ file trong `results/` có mã commit trong tên. Không chép tay.
- Ngưỡng chỉ chọn trên validation, không bao giờ chỉnh bằng tập test.

## 9. Các bước nộp một việc

1. `git switch main && git pull`
2. `git switch -c ten/viec` (ví dụ `cuong/giam-bao-nham`)
3. Sửa code, chạy `ruff check src app scripts tests` và `python -m pytest -q tests`
4. `git add <file>` rồi `git commit -m "fix(features): ..." -m "Refs: #9"`
5. `git push -u origin ten/viec`
6. Lên GitHub bấm "Compare & pull request", điền mẫu PR, dòng đầu ghi `Closes #9`, dán bảng số liệu trước/sau nếu đổi dữ liệu, đặc trưng hoặc mô hình.
7. Chờ CI xanh và Duy Anh duyệt. Có góp ý thì sửa trên cùng nhánh, commit tiếp, PR tự cập nhật.

Thuật ngữ, lịch song song và mốc kiểm tra: xem `00_Ke_hoach_tong`.
