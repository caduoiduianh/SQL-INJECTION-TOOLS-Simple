# Cách làm việc chung

## Nhánh và commit
- `main` luôn chạy được và kiểm thử xanh. **Không commit thẳng lên `main`.**
- Mỗi việc một nhánh, đặt tên theo mảng: `data/<mô-tả>`, `features/<mô-tả>`, `models/<mô-tả>`, `app/<mô-tả>`.
  Ví dụ: `data/parse-csic`, `features/tfidf-tuning`.
- Commit nhỏ, message nói rõ làm gì. Mở Pull Request vào `main`, nhờ một người xem trước khi gộp.
- Trước khi mở Pull Request: `python -m pytest -q tests` phải xanh.

## Không commit
- Dữ liệu thật (`data/raw`, `data/processed`, `data/external`) và mô hình (`*.joblib`): đã nằm trong `.gitignore`.
  Ghi cách tạo lại vào README hoặc `data/README.md`.
- Mật khẩu, khóa, token.

## Tránh đụng nhau
- Mỗi mảng chủ yếu sửa file của mảng mình (xem `docs/TASKS.md`). Cần sửa file của mảng khác thì báo người phụ trách trước.
- `patterns.py` là nguồn mẫu regex dùng chung: sửa ở đây sẽ ảnh hưởng baseline, đặc trưng, bộ lọc nhãn và giao diện. Chạy lại kiểm thử sau khi sửa.
- Dùng công cụ AI (Claude, Antigravity...): mỗi bên làm trên **nhánh riêng**, không sửa cùng một file cùng lúc.

## Thứ tự phụ thuộc
1. Dữ liệu thật (Mảng 1) là điều kiện để chạy kết quả thật. Trong lúc chờ, các mảng khác dùng `data/sample/` (giả) để phát triển code.
2. Đặc trưng (Mảng 2) → so sánh thuật toán (Mảng 3) → XGBoost chính thức và giao diện (Mảng 4).

## Ghi chép
Quyết định quan trọng và vấn đề gặp phải ghi vào `sandbox/R4/PROJECT_LOG.md` (mục Quyết định, mục Vấn đề), kèm ngày.
