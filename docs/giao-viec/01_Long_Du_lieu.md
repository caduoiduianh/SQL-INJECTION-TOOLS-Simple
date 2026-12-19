# GIAO VIỆC: LONG

Đề tài: Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning · Cập nhật 18/12/2026

**Mảng:** Dữ liệu · **GitHub:** ChauuLognn

## 1. Vai trò

Long phụ trách dữ liệu: khối `src/sqlidata` (Long viết, đã vào main qua PR #15), kiểm tra chất lượng nhãn và tập vàng. Dữ liệu sai thì mọi con số phía sau đều sai, nên phần của Long là nền móng. Tập vàng là bằng chứng chính để trả lời hội đồng rằng mô hình học dấu hiệu SQLi thật chứ không chỉ học lại luật gán nhãn.

## 2. Đọc trước

- `data/README.md`
- `docs/du-lieu/quy_tac_gan_nhan.md`
- `docs/du-lieu/data_card.md`
- `src/sqlidata/` (build.py, labelers.py, dedup.py, audit.py, leakage_audit.py)

## 3. Lịch chung

| Giai đoạn | Thời gian | Kết quả phải có |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng (28/12), mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Sau 31/12 không thêm tính năng mới |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Chạy thử toàn bộ từ dữ liệu thô đến cảnh báo trên app, sửa lỗi, chốt số liệu, bản nháp báo cáo đủ các phần |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày và demo với thầy, sửa theo góp ý, nộp bản cuối ngày 18/01 |

## 4. Việc giai đoạn 1 (đến 31/12)

| # | Issue | Việc | Hạn |
|---|---|---|---|
| 1 | #5 (và #4 cùng nhóm) | Hoàn tất kiểm tay nhãn | 21/12/2026 |
| 2 | #6 | Tìm hiểu xung đột nhãn SR-BH | 24/12/2026 |
| 3 | #7 | Lập tập vàng gán tay | 29/12/2026 |

### Việc 1. Hoàn tất kiểm tay nhãn · #5 (và #4 cùng nhóm) · hạn 21/12/2026

#### Vì sao phải làm

Ngày 18/12 Long đã rà 4 nguồn trên một bộ dữ liệu tự dựng và không thấy nhãn sai (sqli_aug nghi 1/50). Còn thiếu ba thứ: SR-BH (nguồn có vấn đề nhãn nặng nhất), kiểm luật có bỏ sót SQLi không, và kiểm trên đúng bộ dữ liệu nhóm dùng để train.

#### Cần biết

Luật gán nhãn CSIC chỉ đánh dấu những request nó nhận ra là SQLi; request "bất thường" nào luật không nhận ra sẽ thành nhãn -1 và bị loại. Rà nhãn 1 chỉ cho biết luật có gán nhầm không; muốn biết luật có bỏ sót không thì phải rà nhóm -1. Với 50 mẫu, 0 lỗi chỉ cho phép nói "tỉ lệ sai dưới khoảng 6%", không phải 0%.

#### Các bước

1. Nhận dữ liệu gốc SR-BH (`data_capec_multilabel.csv`) và HttpParams (`payload_full.csv`) từ Duy Anh qua Drive, đặt vào `data/raw/` như `data/README.md`.
2. Dựng lại `data/processed/` bằng đúng lệnh `python -m sqlidata.build ... --hardneg 6000 --sqli-aug 2000`. Kiểm tra số dòng: train 79.694, val 26.561, test 26.555. Lệch thì báo Duy Anh.
3. Rà 50 mẫu nhãn 1 và 50 mẫu nhãn 0 của SR-BH, theo phép thử ở mục 2 của `quy_tac_gan_nhan.md`.
4. Rà 50 mẫu CSIC trong `other_attack.jsonl`: có SQLi nào bị luật bỏ sót không.
5. Rà lại HttpParams trên bản vừa dựng (bản 18/12 là bản v0 khác).
6. Ghi kết quả vào `results/kiem_tay_nhan.md`: số rà, số nghi sai, tỉ lệ kèm cận trên (0/50 → dưới ~6%), seed lấy mẫu, danh sách ID nghi sai.
7. Dọn nhánh: bỏ thư mục `sandbox/R1/SQL-INJECTION-data/` (repo chỉ giữ một bản `src/sqlidata`), trả `.gitignore` về như main (chỉ giữ dòng `!results/kiem_tay_nhan.md`), sửa link quy tắc trỏ về `docs/du-lieu/quy_tac_gan_nhan.md`.
8. Đưa câu hỏi "dấu backtick đứng sau con số (ví dụ `keyword=2026` kèm một backtick) có tính là dò tìm không" vào issue #4.
9. Mở PR, dòng đầu ghi `Closes #5`.

| Mục | Nội dung |
|---|---|
| Nộp | `results/kiem_tay_nhan.md` có đủ 5 nguồn + nhóm other_attack của CSIC. |
| Xong khi | PR đã merge. |
| Chờ ai | Duy Anh gửi dữ liệu gốc (19/12) |
| Ai chờ mình | Cả nhóm: biết dữ liệu đáng tin đến đâu để viết báo cáo |

### Việc 2. Tìm hiểu xung đột nhãn SR-BH · #6 · hạn 24/12/2026

#### Vì sao phải làm

Khi dựng dữ liệu, khoảng 20.000 mẫu SR-BH bị bỏ vì cùng một request mà có hai nhãn khác nhau. Audit còn cho `meta_only_auc = 0,65`: chỉ nhìn "vỏ" request (method, độ dài, đường dẫn...) mà không nhìn nội dung đã đoán nhãn tốt hơn đoán bừa (0,5). Nghĩa là mô hình có thể học mẹo của bộ dữ liệu thay vì học dấu hiệu SQLi.

#### Cần biết

AUC 0,5 là đoán bừa, 1,0 là đoán đúng hết. Mục tiêu là đưa meta_only_auc về gần 0,5, hoặc giải thích được vì sao không về được.

#### Các bước

1. Mở `data/processed/manifest.json`, mục `dedup`: ghi `label_conflict_removed`, `near_label_conflict_removed` theo nguồn.
2. Lấy 20 ví dụ xung đột của SR-BH, xem vì sao cùng request mà hai nhãn (nhãn CAPEC gốc, cách adapter `srbh2020.py` quy đổi).
3. Đọc `src/sqlidata/audit.py` và `leakage_audit.py` để biết meta_only_auc dùng những trường "vỏ" nào; thử bỏ từng trường xem trường nào làm lộ nhãn.
4. Đề xuất cách xử lý (sửa adapter, sửa `scrub.py` để xóa dấu vết, hoặc chấp nhận và ghi giới hạn); sửa nếu kịp, kèm kiểm thử trong `tests/sqlidata/`.
5. Ghi kết quả vào `docs/du-lieu/` (file mới `R1-SRBH-xung-dot.md`): số liệu trước/sau, nguyên nhân, cách xử lý.
6. Mở PR, `Closes #6`.

| Mục | Nội dung |
|---|---|
| Nộp | File phân tích trong `docs/du-lieu/`; nếu sửa code thì có test. |
| Xong khi | PR đã merge; meta_only_auc gần 0,5 hơn hoặc có giải thích bằng văn bản. |
| Chờ ai | Không |
| Ai chờ mình | Duy Anh đóng băng dữ liệu 28/12 (sửa adapter sau 28/12 là không kịp dùng) |

### Việc 3. Lập tập vàng gán tay · #7 · hạn 29/12/2026

#### Vì sao phải làm

Nhãn SQLi của CSIC do luật gán, nên điểm cao trên CSIC có thể chỉ vì mô hình học lại luật. Tập vàng do người gán, độc lập với luật, là thước đo cuối cùng để chứng minh mô hình học thật.

#### Cần biết

Tập vàng không dùng để học, chỉ để chấm. `label_tier = "gold"`. Mức đồng ý giữa hai người gán đo bằng Cohen's kappa; yêu cầu ≥ 0,8, thấp hơn thì phải sửa quy tắc rồi gán lại.

#### Các bước

1. Chờ #4 chốt quy tắc (21/12).
2. Lấy khoảng 600 mẫu từ tập **test** (không lấy từ train), theo `quy_tac_gan_nhan.md` mục 4: ~1/3 ca biên (dò tìm, SQL sai cú pháp, text giống SQL), ~1/3 payload làm rối, ~1/3 bình thường khó (dấu nháy, từ khóa SQL, tiếng Việt). Ghi seed.
3. Gán tay từng mẫu theo phép thử cốt lõi, ghi nhãn và một dòng lý do cho ca khó.
4. Đưa Duy Anh khoảng 150 mẫu để gán độc lập (Duy Anh không xem nhãn của Long), tính Cohen's kappa.
5. Lưu danh sách ID + nhãn vàng (file nhỏ, không chứa request thô) vào `data/gold/` hoặc `results/`, thống nhất với Duy Anh; ghi cách lấy mẫu, seed, kappa vào `docs/du-lieu/data_card.md`.
6. Mở PR, `Closes #7`.

| Mục | Nội dung |
|---|---|
| Nộp | File nhãn vàng, data card cập nhật, kappa. |
| Xong khi | PR đã merge; kappa ≥ 0,8 (hoặc đã sửa quy tắc và gán lại). |
| Chờ ai | #4 chốt quy tắc; Duy Anh gán chéo |
| Ai chờ mình | Linh chấm mô hình trên tập vàng (30/12) |

## 5. Giai đoạn 2 (01/01 – 10/01): kiểm thử và sửa lỗi

- Sửa lỗi liên quan dữ liệu khi kiểm thử đầu cuối phát hiện.
- Hoàn thiện `data_card.md`: nguồn, giấy phép (CSIC còn thiếu), số lượng, cách lọc, giới hạn.
- Viết phần **Dữ liệu** của báo cáo: nguồn, schema, loại trùng, chia tập, kiểm tay nhãn, tập vàng, giới hạn.

## 6. Giai đoạn 3 (11/01 – 18/01): nghiệm thu

- Trình bày phần dữ liệu (khoảng 5 phút).
- Chuẩn bị trả lời: nhãn có đáng tin không? Có rò rỉ giữa train và test không? Vì sao không tin điểm trên CSIC và HttpParams?

## 7. Lưu ý riêng

- Kết quả kiểm tay nhãn ngày 18/12 làm rất đúng cách (có seed, ghi rõ giới hạn). Giữ cách làm này cho #6 và #7.
- Sau 28/12 không đổi adapter hay quy tắc lọc nữa; phát hiện gì thì ghi vào phần giới hạn.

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
