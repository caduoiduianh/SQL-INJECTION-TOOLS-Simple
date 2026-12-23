# Báo cáo kiểm thử cài đặt và chạy từ đầu (`README.md` & `data/README.md`)

- **Thư mục kiểm thử độc lập:** `/tmp/sqli-fresh-check` (clone mới từ `https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git`, commit `5b703f7` trên `main`)
- **Môi trường:** Linux, Python 3.14 (`.venv`), không sửa bất kỳ dòng code nào.

## 1. Kết quả và thời gian từng bước

| # | Bước | Lệnh đã chạy | Trạng thái | Thời gian | Ghi chú / Lỗi nguyên văn |
|---:|---|---|---|---:|---|
| 1 | Clone repo mới | `git clone https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git /tmp/sqli-fresh-check` | Thành công (exit 0) | 1.78s | HEAD tại `5b703f7` |
| 2 | Tạo venv | `python -m venv .venv` | Thành công (exit 0) | 1.56s | — |
| 3 | Cài thư viện | `pip install -r requirements.txt ruff` | Thành công (exit 0) | 18.79s | Cài đủ pandas, numpy, scikit-learn, xgboost, streamlit, datasketch, pytest, ruff |
| 4 | Kiểm tra lint | `export PYTHONPATH=src && ruff check src app scripts tests` | Thành công (exit 0) | 0.01s | `All checks passed!` |
| 5 | Chạy pytest | `python -m pytest -q` | Thành công (exit 0) | 1.97s | `148 passed in 1.46s` |
| 6 | Copy `data/raw` | `cp -a .../data/raw/* data/raw/` | Thành công (exit 0) | 0.13s | Copy `csic2010`, `HttpParamsDataset`, `srbh2020`, `payloads` |
| 7 | Dựng dữ liệu | `python -m sqlidata.build --csic-dir data/raw/csic2010 --httpparams data/raw/HttpParamsDataset/payload_full.csv --srbh data/raw/srbh2020/data_capec_multilabel.csv --hardneg 6000 --sqli-aug 2000 --out data/processed` | Thành công (exit 0) | 371.06s | Nạp `265.408` mẫu; `train=79.694`, `val=26.561`, `test=26.555`; khớp SHA-256 |
| 8 | Kiểm tra rò rỉ (`audit`) | `python -m sqlidata.audit --dir data/processed` | Thành công (exit 0) | 42.81s | `[1] group leak: OK`; `source-only AUC = 0.638`; `meta-only AUC = 0.638 -> KHUÔN ĐANG LỘ NHÃN` |
| 9 | Tạo `test_external` | `python -m sqli.data external --payloads data/raw/payloads` | **Lỗi (exit 1)** | 0.81s | Lỗi nguyên văn: `Không thấy file .txt nào trong data/raw/payloads` |
| 10 | Huấn luyện XGBoost | `python -m sqli.train train-xgb --data data/processed --mode AB` | Thành công (exit 0) | 704.16s | Lưu `models/xgb_sqli.joblib` (`threshold=0.0348`, `f1=0.9780`, `recall=0.9984`, `fpr=0.0301`) |
| 11 | Chạy Streamlit | `streamlit run app/streamlit_app.py --server.headless true --server.port 8519` | Thành công | 0.59s | Server Uvicorn lên cổng 8519, healthcheck OK; kiểm tra `AppTest`: `0` exception, hiện `Đang dùng: XGBoost (AB)` (`1.69s`) |

## 2. Thông báo lỗi nguyên văn gặp phải

Khi chạy đúng lệnh ở dòng 47 của `data/README.md`:
```bash
python -m sqli.data external --payloads data/raw/payloads
```
Kết quả trả về mã lỗi `1` với thông báo nguyên văn:
```text
Không thấy file .txt nào trong data/raw/payloads
```

## 3. Các điểm `README.md` và `data/README.md` còn thiếu hoặc sai

1. **`data/README.md` sai đường dẫn giữa bảng nguồn và lệnh `sqli.data external`:**
   - Bảng nguồn (dòng 25) hướng dẫn đặt payload công khai vào thư mục con `data/raw/payloads/{seclists,payloadsallthethings}/`.
   - Phần lệnh dựng dữ liệu (dòng 47) lại ghi `python -m sqli.data external --payloads data/raw/payloads`.
   - Trong khi đó `build_external()` ở `src/sqli/data.py` dùng `Path(payload_dir).glob("*.txt")` (không đệ quy vào thư mục con), nên chạy đúng theo `data/README.md` bị lỗi ngay lập tức.
2. **`README.md` thiếu bước `train-xgb` trong luồng chạy thật:**
   - Mục `Bắt đầu nhanh` của `README.md` chỉ có `python -m sqli.train compare --data data/sample` rồi `streamlit run app/streamlit_app.py`, không nhắc lệnh `python -m sqli.train train-xgb --data data/processed --mode AB`.
   - Nếu người mới làm theo `README.md` và `data/README.md` mà không đọc `src/sqli/train.py` hoặc cảnh báo trong giao diện Streamlit, `models/xgb_sqli.joblib` sẽ chưa được tạo và app sẽ chạy bằng `baseline-luật`.
3. **`data/README.md` còn thiếu giấy phép của `CSIC 2010`:**
   - Dòng 31 trong bảng nguồn vẫn ghi `_(chưa ghi)_` ở cột giấy phép / điều khoản cho `CSIC 2010`.
