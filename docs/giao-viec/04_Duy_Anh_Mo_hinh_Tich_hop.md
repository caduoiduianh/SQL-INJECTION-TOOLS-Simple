# GIAO VIỆC: DUY ANH

Đề tài: Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng Machine Learning · Cập nhật 18/12/2026

**Mảng:** Trưởng nhóm: mô hình cuối, tích hợp, điều phối · **GitHub:** caduoiduianh

## 1. Vai trò

Duy Anh giữ lịch, gỡ vướng cho cả nhóm, review và merge PR, train mô hình cuối, ghép toàn hệ thống và tổng hợp báo cáo.

## 2. Đọc trước

- `docs/giao-viec/00_Ke_hoach_tong.md`
- `CONTRIBUTING.md`
- `src/sqli/train.py`, `src/sqli/model_io.py`
- `results/stress_v2.md`

## 3. Lịch chung

| Giai đoạn | Thời gian | Kết quả phải có |
|---|---|---|
| 1. Hoàn thành | 19/12 – 31/12/2026 | Dữ liệu đóng băng (28/12), mô hình cuối, bảng so sánh cuối, app đủ 5 chức năng. Sau 31/12 không thêm tính năng mới |
| 2. Kiểm thử và sửa lỗi | 01/01 – 10/01/2027 | Chạy thử toàn bộ từ dữ liệu thô đến cảnh báo trên app, sửa lỗi, chốt số liệu, bản nháp báo cáo đủ các phần |
| 3. Nghiệm thu | 11/01 – 18/01/2027 | Trình bày và demo với thầy, sửa theo góp ý, nộp bản cuối ngày 18/01 |

## 4. Việc giai đoạn 1 (đến 31/12)

| # | Issue | Việc | Hạn |
|---|---|---|---|
| 1 | (không issue) | Gỡ vướng đầu kỳ | 19/12 – 21/12/2026 |
| 2 | (không issue) | Review PR và đóng băng dữ liệu | Liên tục; đóng băng 28/12 |
| 3 | #12 | Mô hình cuối | 31/12/2026 |
| 4 | (không issue) | Khung báo cáo | 31/12/2026 |

### Việc 1. Gỡ vướng đầu kỳ · (không issue) · hạn 19/12 – 21/12/2026

#### Vì sao phải làm

Cường và Linh chưa có hoạt động nào trên repo; Long đang bị chặn vì thiếu dữ liệu gốc.

#### Các bước

1. Gửi Long dữ liệu gốc SR-BH, HttpParams và bộ stress qua Drive.
2. Gọi riêng Cường, Linh: cài môi trường, chạy `pytest` cùng nhau nếu cần.
3. Gửi biên bản họp 18/12 vào nhóm.
4. Gửi Linh file `results/compare_<mã>.csv` chạy lại ngày 18/12.

| Mục | Nội dung |
|---|---|
| Xong khi | Mốc 21/12 đạt: ai cũng chạy được code. |
| Chờ ai | Không |
| Ai chờ mình | Không |

### Việc 2. Review PR và đóng băng dữ liệu · (không issue) · hạn Liên tục; đóng băng 28/12

#### Vì sao phải làm

PR nằm chờ là cả nhóm chờ. Bản dữ liệu chung là điều kiện để số liệu cuối so được với nhau.

#### Các bước

1. Review PR trong ngày: CI xanh, đúng phạm vi issue, có bảng trước/sau nếu đổi số; merge bằng Squash and merge.
2. 28/12: sau khi #8, #9, #10 merge, dựng lại `data/processed` **có `--loc-srbh`** theo `data/README.md`, ghi mã commit và hash từ `manifest.json` vào issue #22, báo cả nhóm.
3. Gán chéo 100 mẫu tập vàng (27–28/12): `python scripts/tap_vang.py gan --nguoi duyanh --cheo`, không xem nhãn của Long.

| Mục | Nội dung |
|---|---|
| Xong khi | Bản dữ liệu đóng băng có mã commit. |
| Chờ ai | #6, #9 |
| Ai chờ mình | Linh (#11 bản cuối) |

### Việc 3. Mô hình cuối · #12 · hạn 31/12/2026

#### Vì sao phải làm

App cần một mô hình cuối, train trên bản đóng băng, ngưỡng chọn theo cách mới của #10, thuật toán theo kết luận #11.

#### Các bước

1. Train mô hình theo kết luận #11 (nếu là XGBoost: `python -m sqli.train train-xgb --data data/processed --mode ABC --tfidf compact --bo-sung`).
2. Lọc payload chặt hơn (bỏ payload không có cú pháp SQL như `21 %`, `+sqlvuln`), chấm `stress_v3`.
3. Lưu số vào `results/` kèm mã commit; ghép vào app cùng Cường.

| Mục | Nội dung |
|---|---|
| Nộp | `results/stress_v3.md`, file meta mô hình. |
| Xong khi | App chạy với mô hình cuối. |
| Chờ ai | #10, #11 |
| Ai chờ mình | Giai đoạn 2 |

### Việc 4. Khung báo cáo · (không issue) · hạn 31/12/2026

#### Vì sao phải làm

Mỗi người cần biết phần mình viết và số liệu cần ghi lại từ bây giờ.

#### Các bước

1. Mục lục báo cáo theo mục tiêu a–d và sản phẩm a–b.
2. Phân công từng phần; mẫu bảng số liệu dùng chung.

| Mục | Nội dung |
|---|---|
| Nộp | File khung báo cáo. |
| Xong khi | Đã gửi nhóm. |
| Chờ ai | Không |
| Ai chờ mình | Không |

## 5. Giai đoạn 2 (01/01 – 10/01): kiểm thử và sửa lỗi

- #14: kiểm thử đầu cuối trên máy sạch, từ dữ liệu thô đến cảnh báo trên app; ghi mỗi lỗi thành issue và giao người sửa.
- Chốt bảng số liệu cuối có mã commit: test chung, từng nguồn, external, tập vàng, stress.
- Liệt kê giới hạn đã biết; đối chiếu mục tiêu a–d, sản phẩm a–b.
- Ghép bản nháp báo cáo trước 10/01.

## 6. Giai đoạn 3 (11/01 – 18/01): nghiệm thu

- Gửi thầy báo cáo và hướng dẫn chạy demo; hẹn lịch nghiệm thu.
- Trình bày tổng quan, điều phối phần trình bày của nhóm.
- Tổng hợp góp ý, giao sửa, nộp bản cuối 18/01.

## 7. Lưu ý riêng

- Mốc 24/12: ai chưa có PR thì nói chuyện riêng và chia lại việc ngay, áp dụng thứ tự cắt.
- Trước khi công khai repo: hỏi trường về quyền sở hữu và giấy phép.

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
