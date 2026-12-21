# Cách làm việc chung

Quy trình đầy đủ nằm ở **[`CONTRIBUTING.md`](../CONTRIBUTING.md)**:
issue → nhánh → commit ký số → pull request → CI xanh → review → merge vào main (Squash and merge).

Điểm riêng của dự án này:
- Không commit dữ liệu gốc (`data/raw`), file `data/processed/*.jsonl` chưa nén và file mô hình (`*.joblib`).
  Được commit (quyết định #22): `results/*` (tên có mã commit, không ghi đè), bản nén `data/processed/*.jsonl.xz`,
  `data/external/test_external.csv`, `data/stress/bo_100k_v2.csv`.
- `src/sqli/patterns.py` là nguồn mẫu regex dùng chung: sửa ở đây ảnh hưởng baseline, đặc trưng, bộ lọc nhãn và giao diện.
- Ngưỡng chọn trên validation, không chỉnh bằng test. Ghi số liệu thật vào PR, không bịa.
- Dùng công cụ AI (Claude, Antigravity...): mỗi bên một nhánh, một issue; không sửa cùng một file cùng lúc;
  không ghi tên công cụ AI hay `Co-Authored-By` của AI trong commit; AI chỉ đẩy nhánh, người mới mở PR và merge.

Thứ tự phụ thuộc:
1. Dữ liệu thật (Mảng 1) là điều kiện để có kết quả thật. Trong lúc chờ, các mảng khác dùng `data/sample/` (giả).
2. Đặc trưng (Mảng 2) → so sánh thuật toán (Mảng 3) → XGBoost chính thức và giao diện (Mảng 4).

Quyết định quan trọng và vấn đề gặp phải ghi vào issue hoặc PR liên quan, kèm ngày.
