# Mô hình

File mô hình không nằm trong Git. Tải ở trang [Releases](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases).

| Phiên bản | File | Cấu hình | Ngưỡng | SHA-256 |
|---|---|---|---:|---|
| v1.0.0 | `xgb_cuoi_96916ed.joblib` | XGBoost, đặc trưng ABC Compact, 12.000 mẫu bổ sung, seed 42 | 8,65% | `c97cb31bde231428fac21952b18be678cbcdfc5b09d77ab560b3956d2517beb3` |

Chép file vào thư mục này và đổi tên thành `xgb_sqli.joblib`, hoặc trỏ biến môi trường `SQLI_MODEL` tới file. Mô hình cần đúng phiên bản thư viện trong `requirements-v1.txt`.

Chỉ nạp file tải từ trang Releases và đúng mã SHA-256, vì file `.joblib` có thể chạy mã khi nạp.
