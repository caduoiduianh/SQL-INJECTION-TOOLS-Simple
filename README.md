# SQL-INJECTION-TOOLS-Simple

SQL Injection detection tool using machine learning.

Đề tài: **Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng ML.**
Phạm vi: **chỉ SQL Injection** (không xử lý XSS hay các lỗ hổng khác).

## Mục tiêu MVP (phải đủ cả 4 + 2 sản phẩm)

| | Nội dung |
|---|---|
| a | Xác định và trích xuất đặc trưng của HTTP request liên quan SQLi |
| b | Mô hình ML phân loại request: bình thường / có dấu hiệu SQLi |
| c | Thực nghiệm, so sánh, đánh giá một số thuật toán để chọn mô hình |
| d | Công cụ thử nghiệm phát hiện và cảnh báo SQLi từ HTTP request |
| Sản phẩm | (1) Mô hình + kết quả so sánh thuật toán. (2) Công cụ demo nhập/thu nhận request và cảnh báo |

Đã chốt: phân loại nhị phân; dữ liệu CSIC 2010 + SR-BH 2020 + HttpParams + mẫu bình thường khó tự sinh (khối `sqlidata`), payload công khai làm tập test nguồn khác; đặc trưng nhóm A (thủ công) + nhóm B (TF-IDF n-gram ký tự);
XGBoost là ứng viên chính, so sánh với Logistic Regression, Linear SVM, Random Forest và baseline luật cứng;
ngưỡng MVP: **Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2%**; deadline **18/01/2027**.

## Bắt đầu nhanh (CachyOS / Linux)

```bash
git clone https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git
cd SQL-INJECTION-TOOLS-Simple
python -m venv .venv
source .venv/bin/activate.fish        # bash/zsh: source .venv/bin/activate
pip install -r requirements.txt ruff   # ruff: kiểm tra lỗi trình bày, CI cũng chạy

export PYTHONPATH=src                 # fish: set -x PYTHONPATH src
ruff check src app scripts tests
python -m pytest -q                   # phải xanh
python scripts/make_sample_data.py    # sinh dữ liệu GIẢ để chạy thử
python -m sqli.train compare --data data/sample
# Khi chạy với dữ liệu thật (đã dựng data/processed theo data/README.md):
# python -m sqli.data external --payloads data/raw/payloads --benign data/raw/benign
# python -m sqli.train train-xgb --data data/processed --mode AB
streamlit run app/streamlit_app.py
```

> Dữ liệu trong `data/sample/` là **dữ liệu giả**, điểm số trên đó (gần 100%) **vô nghĩa**.
> Chỉ để kiểm tra code chạy được. Kết quả thật phải chạy trên CSIC 2010 (xem `data/README.md`).

## Cấu trúc

```
src/sqlidata/    khối dữ liệu: đọc nguồn, gán nhãn, xóa dấu vân tay, loại trùng, chia 60/20/20 theo cụm
src/sqli/        mã nguồn chính
  patterns.py      mẫu regex SQLi dùng chung
  preprocess.py    tách request, giải mã URL nhiều lớp, chuẩn hóa
  data.py          đọc dữ liệu đã dựng (jsonl), tạo tập test nguồn khác
  features.py      đặc trưng nhóm A + nhóm B (TF-IDF)
  baseline.py      baseline luật cứng
  models.py        XGBoost, Logistic Regression, Linear SVM, Random Forest
  evaluate.py      Recall, F1, FPR, ROC-AUC, PR-AUC; ngưỡng chọn trên validation
  train.py         lệnh compare / train-xgb
  explain.py       dấu hiệu + tô sáng đoạn đáng ngờ cho giao diện
  model_io.py      lưu / nạp mô hình
app/streamlit_app.py   giao diện demo
scripts/               sinh dữ liệu giả, chấm bộ stress (cham_stress.py)
tests/                 kiểm thử
data/                  raw/ (không commit), processed/ (*.jsonl.xz đã nén), external/, stress/, sample/ (giả); đọc data/README.md
docs/du-lieu/          data card, quy tắc gán nhãn, báo cáo dữ liệu của R1
docs/giao-viec/        hướng dẫn chi tiết việc của từng người
docs/                  TASKS.md (việc cần làm), WORKFLOW.md
results/               kết quả thực nghiệm dùng chung; đọc results/README.md
```

## Đọc gì trước?
1. `docs/TASKS.md`: việc của từng mảng, đã có gì và còn thiếu gì.
2. `CONTRIBUTING.md`: quy trình issue → nhánh → commit ký số → PR → CI → review → merge.

## Giới hạn đã biết (MVP)

- **Code SQL hợp lệ do người dùng gửi** (hỏi bài, nộp bài tập SQL, bài viết bàn về SQLi) dễ bị báo nhầm: nội dung giống hệt SQLi,
  chỉ khác ngữ cảnh mà mô hình không thấy. Báo cáo tách riêng. Xem `docs/du-lieu/quy_tac_gan_nhan.md` mục 3.
- **Chỉ soi đường dẫn, tham số, body và giá trị Cookie.** SQLi trong header khác (User-Agent, Referer...) không được phát hiện.

## Giấy phép

Mã nguồn phát hành theo giấy phép **MIT**, xem file [`LICENSE`](LICENSE).
Giấy phép này **chỉ áp dụng cho mã nguồn**. Dữ liệu bên ngoài (CSIC 2010, các danh sách payload công khai)
tuân theo giấy phép của nguồn gốc, không đưa lên repo; xem `data/README.md`.
