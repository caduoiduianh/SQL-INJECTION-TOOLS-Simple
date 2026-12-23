# GIAO VIỆC: CƯỜNG

Đề tài: Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning · Cập nhật 18/12/2026

**Mảng:** Đặc trưng, rồi giao diện · **GitHub:** luogcuog

## 1. Vai trò

Cường phụ trách mục tiêu a của đề tài (đặc trưng) và phần giao diện. Việc #9 kéo trực tiếp con số báo nhầm, chỉ tiêu duy nhất dự án chưa đạt (hiện 3%, mục tiêu tối đa 2%). Đây là việc quan trọng nhất của giai đoạn 1.

## 2. Đọc trước

- `src/sqli/preprocess.py` (tách request, giải mã, chuẩn hóa)
- `src/sqli/patterns.py`, `src/sqli/features.py` (16 đặc trưng A, TF-IDF B)
- `src/sqlidata/adapters/hardneg.py` (các nhóm bình thường khó)
- `results/stress_v2.md` (báo nhầm theo nhóm)
- `app/streamlit_app.py`, `src/sqli/explain.py`

## 3. Lịch chung

| Giai đoạn | Thời gian | Kết quả phải có |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng (28/12), mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Sau 31/12 không thêm tính năng mới |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Chạy thử toàn bộ từ dữ liệu thô đến cảnh báo trên app, sửa lỗi, chốt số liệu, bản nháp báo cáo đủ các phần |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày và demo với thầy, sửa theo góp ý, nộp bản cuối ngày 18/01 |

## 4. Việc giai đoạn 1 (đến 31/12)

| # | Issue | Việc | Hạn |
|---|---|---|---|
| 1 | #8 | Chọn cấu hình đặc trưng | 23/12/2026 |
| 2 | #9 | Giảm báo nhầm | 27/12/2026 |
| 3 | #13 | Hoàn thiện giao diện | 30/12/2026 |

### Việc 1. Chọn cấu hình đặc trưng · #8 · hạn 23/12/2026

#### Vì sao phải làm

Đề tài yêu cầu xác định được đặc trưng nào liên quan đến SQLi (mục tiêu a). Nhóm đang có ba cấu hình A, B, AB nhưng chưa chốt dùng cái nào, và TF-IDF đang để cấu hình mặc định.

#### Cần biết

Đặc trưng nhóm A gồm: length, quote_count, special_count, strong_kw, weak_kw, tautology, union_select, time_based, stacked, info_schema, quote_comment, comment, obf_comment, hex, layers, entropy. Hàm `build_features(mode, max_tfidf)` trong `features.py` tạo đặc trưng. Mọi so sánh làm trên **validation**. Kết quả 17/12: chỉ dùng nhóm A thì F1 ~0,90 và báo nhầm 17–19% trên tập external; nhóm B là phần quyết định. Báo cáo cần giải thích vì sao A yếu.

#### Các bước

1. Đọc `preprocess.py` và `features.py`; viết mỗi đặc trưng nhóm A một dòng giải thích (dùng cho báo cáo).
2. Chạy `python -m sqli.train compare --data data/processed --modes A B AB --models logreg xgb --out results/cuong_dactrung_<mã commit>.csv` để có số nền.
3. Thử 3–4 cấu hình TF-IDF (khoảng n-gram 1–3, 2–5, 3–6; `max_features` 20k/50k/100k; `min_df` 1/2/5) bằng cách sửa tham số trong `features.py` trên nhánh riêng; ghi kết quả validation từng lần.
4. Xem feature importance (XGBoost `feature_importances_`, hệ số Logistic Regression) để giải thích vì sao nhóm A yếu và đặc trưng nào đóng góp nhiều nhất.
5. Chọn cấu hình trên validation: recall ≥ 99% và FPR ≤ 2%, trong số đó lấy FPR thấp nhất (quyết định #24, đổi ngày 22/12). Đã chốt **XGBoost AB Compact**; ghi lý do.
6. Mở PR: sửa `features.py` (nếu đổi), file kết quả, bảng giải thích đặc trưng trong `docs/dac-trung.md`. `Closes #8`.

| Mục | Nội dung |
|---|---|
| Nộp | Bảng so sánh, `docs/dac-trung.md` (giải thích 16 đặc trưng + cấu hình chọn + lý do). |
| Xong khi | PR đã merge. |
| Chờ ai | Không |
| Ai chờ mình | Cường làm #9 trên cấu hình này; Linh dùng cho bảng so sánh cuối |

### Việc 2. Giảm báo nhầm · #9 · hạn 27/12/2026

#### Vì sao phải làm

Trên bộ kiểm thử 100k (stress_v2), mô hình báo nhầm ~36% ở nhóm ký hiệu và mật khẩu, ~10% ở tên có dấu nháy, ~7% ở chữ có từ khóa SQL. SQLi nằm trong cookie, dính liền giá trị (ví dụ `gio_id=DH8812OR NOT 9160=8065`) chỉ bắt được ~90%, kém các vị trí khác (94–96%).

#### Cần biết

Báo nhầm có thể do đặc trưng nhóm A đếm ký tự đặc biệt quá thô (mật khẩu nhiều ký hiệu bị coi là đáng ngờ), hoặc do thiếu mẫu "bình thường khó" để học. Có hai cách sửa: sửa đặc trưng/tiền xử lý, hoặc thêm mẫu vào hardneg. Sửa gì cũng phải đo lại cả recall để không đổi báo nhầm lấy bỏ sót.

#### Các bước

1. Chấm mô hình hiện tại làm số "trước": `python scripts/cham_stress.py --model models/xgb_sqli.joblib --data data/stress/bo_100k_v2.csv --out results/cuong_stress_truoc_<mã commit>.md`. Bộ stress và script đã có trên `main`. Lưu ý: chỉ chọn cách sửa dựa trên validation, bộ stress dùng để đo trước/sau.
2. Lấy 50 ca báo nhầm của các nhóm `ky_hieu`, `mat_khau`, `ten_dau_nhay`, `tu_khoa_sql`.
3. Với từng ca, xem đặc trưng nào đẩy điểm lên (giá trị đặc trưng A; với XGBoost có thể xem `feature_importances_`).
4. Sửa: ví dụ không đếm ký hiệu khi không có dấu hiệu đóng chuỗi; tách dấu nháy trong tên riêng; xử lý giá trị cookie dính liền (`DH8812OR`). Hoặc thêm mẫu vào `hardneg.py`.
5. Viết kiểm thử cho ca khó trong `tests/`: `O'Brien`, mật khẩu nhiều ký hiệu, mã hóa 3–4 lớp, comment lồng.
6. Train lại (`python -m sqli.train train-xgb --data data/processed --mode AB --tfidf compact --out models/thu.joblib`, cờ `--tfidf` có sau khi PR #39 merge), chấm lại stress; ghi bảng FPR trước/sau từng nhóm và recall tổng.
7. Mở PR, `Closes #9`, dán bảng trước/sau vào mô tả PR.

| Mục | Nội dung |
|---|---|
| Nộp | Code sửa + test + bảng FPR trước/sau theo nhóm. |
| Xong khi | PR đã merge; FPR các nhóm giảm, recall tổng không giảm quá 1 điểm %. |
| Chờ ai | #8 |
| Ai chờ mình | Duy Anh đóng băng 28/12; Linh so sánh cuối; mô hình cuối |

### Việc 3. Hoàn thiện giao diện · #13 · hạn 30/12/2026

#### Vì sao phải làm

Mục tiêu d của đề tài là công cụ cảnh báo. App đã chạy nhưng thanh ngưỡng chưa kéo được xuống thấp, chưa hiện ngưỡng mô hình đề xuất, và phải khởi động lại mới nạp mô hình mới.

#### Cần biết

App ở `app/streamlit_app.py`; ngưỡng mặc định lấy từ file mô hình; mức "cao" đang tạm đặt ≥ 75%. Chạy: `streamlit run app/streamlit_app.py`.

#### Các bước

1. Thanh ngưỡng cho kéo từ 1% (hiện chặn ở 5%).
2. Hiện "ngưỡng đề xuất của mô hình" cạnh thanh kéo, có nút đặt lại về ngưỡng đề xuất.
3. Tự nạp lại khi file mô hình thay đổi (kiểm tra thời gian sửa file).
4. Định lại mức trung bình/cao theo điểm thật của mô hình cuối (bàn với Duy Anh).
5. Ghi rõ giới hạn đã biết ngay trên giao diện: không soi header ngoài cookie; đoạn SQL hợp lệ do người dùng gửi sẽ bị báo nhầm.
6. Kiểm tra bằng mắt đủ 5 chức năng: dán request, tải file log, mẫu có sẵn, kết quả cảnh báo, thanh ngưỡng. Chụp ảnh trước/sau.
7. Mở PR, `Closes #13`, kèm ảnh.

| Mục | Nội dung |
|---|---|
| Nộp | Code app + ảnh chụp. |
| Xong khi | PR đã merge; demo đủ 5 chức năng. |
| Chờ ai | Không |
| Ai chờ mình | Duy Anh ghép mô hình cuối (31/12) |

## 5. Giai đoạn 2 (01/01 – 10/01): kiểm thử và sửa lỗi

- Sửa lỗi giao diện và đặc trưng khi kiểm thử phát hiện.
- Viết phần **Đặc trưng** (danh sách, giải thích, cấu hình chọn) và phần **Giao diện** (5 chức năng, ảnh chụp) của báo cáo.

## 6. Giai đoạn 3 (11/01 – 18/01): nghiệm thu

- Trình bày đặc trưng và chạy demo trực tiếp (khoảng 7 phút).
- Chuẩn bị trả lời: đặc trưng nào quan trọng nhất? Vì sao từng báo nhầm với tên có dấu nháy, đã giảm bằng cách nào?

## 7. Lưu ý riêng

- Trước 21/12 phải chạy được code và `pytest` trên máy. Vướng cài đặt thì nhắn Duy Anh ngay.
- #8 và #9 có hạn sát nhau; nếu đến 24/12 thấy không kịp, báo để chuyển bớt #13 cho Duy Anh.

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
