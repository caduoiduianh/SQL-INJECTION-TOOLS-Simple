# SQL-INJECTION-TOOLS-Simple

Công cụ phát hiện SQL Injection trong HTTP request bằng học máy. Dán một request hoặc tải lên một file log, công cụ chấm điểm nghi ngờ, cảnh báo và tô sáng đoạn đáng ngờ.

Đề tài: **Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng ML.** Phạm vi chỉ gồm SQL Injection, không xử lý XSS hay lỗ hổng khác. Đây là công cụ nghiên cứu và hỗ trợ phân tích, không thay thế tường lửa ứng dụng web.

![Giao diện phát hiện SQL Injection](docs/anh/app_1_phat_hien_sqli.png)

## Chạy công cụ

Cần Python 3.12 trở lên. Trên Linux:

```bash
git clone https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git
cd SQL-INJECTION-TOOLS-Simple
python -m venv .venv
source .venv/bin/activate              # fish: source .venv/bin/activate.fish
pip install -r requirements-v1.txt
```

**Tải mô hình.** File mô hình không nằm trong mã nguồn. Tải `xgb_cuoi_96916ed.joblib` ở trang [Releases](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases), chép vào thư mục `models/` và đổi tên thành `xgb_sqli.joblib`. Kiểm tra mã băm rồi mở giao diện:

```bash
sha256sum models/xgb_sqli.joblib
# phải ra c97cb31bde231428fac21952b18be678cbcdfc5b09d77ab560b3956d2517beb3
streamlit run app/streamlit_app.py
```

Trên Windows (PowerShell), kích hoạt môi trường bằng `.venv\Scripts\Activate.ps1` và kiểm tra mã băm bằng `Get-FileHash models\xgb_sqli.joblib`.

Trình duyệt mở `http://localhost:8501`. Dòng đầu trang phải ghi **XGBoost (ABC compact)**, ngưỡng **8,65%**. Nếu hiện "Chế độ Baseline" thì app chưa tìm thấy file mô hình và đang dùng bộ luật cơ sở. Đặt file ở chỗ khác thì trỏ biến môi trường `SQLI_MODEL` tới file đó.

File `.joblib` có thể chạy mã khi nạp, nên chỉ dùng file tải từ trang Releases của repo này và đúng mã băm ở trên.

### Cách dùng
- **Một request:** chọn mẫu có sẵn hoặc dán HTTP request. Kết quả gồm điểm nghi ngờ, mức cảnh báo và các dấu hiệu tìm thấy.
- **File log:** tải file `.txt`, `.log` hoặc `.csv`, tối đa 500 request mỗi lần, lọc request bị cảnh báo và tải kết quả CSV.
- **Ngưỡng:** mặc định 8,65%. Hạ xuống thì bắt được nhiều hơn nhưng báo nhầm nhiều hơn. Điểm từ 75% trở lên được xếp mức "cao".

## Kết quả

Mục tiêu đặt ra: Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2% trên tập test giữ riêng.

| Tập | Recall | F1 | FPR | Ghi chú |
|---|---:|---:|---:|---|
| **Test** | **99,75%** | **99,14%** | **1,08%** | Kết quả chính thức, 25.932 request, chỉ chấm một lần (31/12/2026) |
| External | 97,34% | 98,65% | 0% | 3.538 request từ nguồn không dùng để huấn luyện |
| Tập vàng | 100% | 88,02% | 30,28% | 300 mẫu khó, hai người gán tay (kappa 0,739), 52 mẫu lệch do AI [phân xử](results/tap_vang_phan_xu.md) |
| Validation | 99,84% | 99,54% | 0,56% | 25.893 request. Dùng để chọn mô hình và ngưỡng, nên không phải kết quả cuối |
| Stress, nửa để dành | 95,56% | | 2,27% | Request sinh theo khuôn khó hơn. FPR không tính nhóm câu SQL hợp lệ |

**Mô hình đạt cả ba mục tiêu trên test, nhưng con số này dựa vào nhãn của nguồn dữ liệu.** Trên tập vàng, 42 trong 43 lượt báo nhầm nằm ở nguồn SR-BH, đúng bằng số request mà nguồn ghi là SQLi còn tập vàng ghi là tấn công khác hoặc nhiễu máy quét. Nói cách khác, mô hình hay xếp nhầm tấn công khác vào SQLi. Phân tích đầy đủ: [phan_tich_ket_qua_cuoi_6f9ad1e.md](results/phan_tich_ket_qua_cuoi_6f9ad1e.md).

Trên validation, bộ luật cơ sở không dùng học máy chỉ bắt được 62,41% số SQLi. Nhóm so sánh Logistic Regression, Linear SVM, Random Forest và XGBoost trên 5 seed:

![So sánh bốn mô hình](results/bieu_do_mo_hinh_e50918d.png)

Chi tiết và lý do chọn XGBoost: [so_sanh_mo_hinh_e50918d.md](results/so_sanh_mo_hinh_e50918d.md). Mọi file kết quả: [results/README.md](results/README.md).

## Cách hoạt động

1. **Tiền xử lý:** tách đường dẫn, tham số, body và giá trị cookie, rồi giải mã URL nhiều lớp.
2. **Trích đặc trưng**, gồm ba nhóm:
   - **A:** đếm dấu hiệu thủ công như dấu nháy, từ khóa SQL, chú thích.
   - **B:** TF-IDF trên cụm 2–5 ký tự.
   - **C:** đổi mỗi từ thành loại (từ khóa, số, chữ, ký hiệu) rồi lấy TF-IDF trên cụm 2–3 loại liền nhau.
3. **Phân loại** bằng XGBoost, huấn luyện thêm 12.000 mẫu bổ sung ở cookie, JSON, đường dẫn và form.
4. **Cảnh báo** khi điểm vượt ngưỡng. Ngưỡng được chọn trên validation, giữ FPR ≤ 2% ở từng nguồn dữ liệu.

Dữ liệu gồm CSIC 2010, SR-BH 2020, HttpParams và mẫu tự sinh: 78.059 request huấn luyện, 25.893 validation, 25.932 test. Xem [data card](docs/du-lieu/data_card.md) và [mô tả đặc trưng](docs/dac-trung.md).

## Giới hạn đã biết

- **Tấn công không phải SQLi** như ShellShock, SSI, chèn mã PHP thường bị xếp thành SQLi. Hãy coi cảnh báo là dấu hiệu cần kiểm tra, không phải kết luận về loại tấn công.
- **Câu SQL hợp lệ do người dùng gửi**, như bài tập hay câu hỏi về SQL, dễ bị báo nhầm vì nội dung giống hệt tấn công.
- **Mật khẩu nhiều ký hiệu**, ví dụ `P@ss!'23#`, có thể bị báo nhầm ở mức trung bình.
- **Tên có dấu nháy** thường được nhận đúng, nhưng vẫn báo nhầm khoảng 4,4% trên nửa stress để dành.
- **Chỉ kiểm tra đường dẫn, tham số, body và cookie.** SQLi trong header khác như User-Agent, Referer không được phát hiện.
- **Nhãn SR-BH có nhiễu:** khoảng 12% mẫu nhãn SQLi của nguồn này trong test trông như loại tấn công khác. Đây là số đếm bằng biểu thức chính quy. Nếu coi chúng không phải SQLi thì FPR trên test là 6,75%.
- Điểm nghi ngờ không phải xác suất tấn công thực tế.

## Huấn luyện lại

```bash
export PYTHONPATH=src                  # fish: set -gx PYTHONPATH src
xz -dk data/processed/train.jsonl.xz data/processed/val.jsonl.xz data/processed/test.jsonl.xz
python -m sqli.train train-xgb --mode ABC --tfidf compact --bo-sung --chi-val --out models/xgb_moi.joblib
```

Giữ `--chi-val` để lệnh chỉ chấm validation. Tập test chỉ được chấm một lần cho cả dự án, bằng `scripts/cham_cuoi.py`. Muốn dựng lại dữ liệu từ nguồn gốc, xem [data/README.md](data/README.md).

Kiểm tra mã nguồn:

```bash
pip install ruff
ruff check src app scripts tests
python -m pytest -q
```

## Cấu trúc

```
app/streamlit_app.py   giao diện
src/sqli/              tiền xử lý, đặc trưng, mô hình, đánh giá
  preprocess.py          tách và giải mã request
  features.py            đặc trưng nhóm A, B và ghép các nhóm
  tokens.py              đặc trưng nhóm C
  bo_sung.py             mẫu huấn luyện bổ sung
  baseline.py            bộ luật cơ sở
  models.py, train.py    bốn thuật toán, lệnh compare và train-xgb
  evaluate.py            chỉ số và cách chọn ngưỡng
  explain.py             dấu hiệu và đoạn tô sáng cho giao diện
  model_io.py            lưu và nạp mô hình
src/sqlidata/          dựng dữ liệu: đọc nguồn, gán nhãn, loại trùng, chia tập
scripts/
  cham_cuoi.py           chấm mô hình cuối
  cham_stress.py         chấm bộ stress 100.000 request
  tap_vang.py            gán nhãn tay và so hai người gán
  ve_so_sanh.py          vẽ biểu đồ so sánh
tests/                 kiểm thử
data/                  dữ liệu đã nén, tập external và stress
docs/                  mô tả dữ liệu, đặc trưng, checklist
models/                nơi đặt file mô hình tải về
results/               kết quả thực nghiệm
```

## Nhóm thực hiện

| Thành viên | Phụ trách |
|---|---|
| [caduoiduianh](https://github.com/caduoiduianh) (trưởng nhóm) | Mô hình cuối, tích hợp, kiểm thử |
| [ChauuLognn](https://github.com/ChauuLognn) | Dữ liệu, quy tắc gán nhãn, tập vàng |
| [luogcuog](https://github.com/luogcuog) | Đặc trưng, giao diện |
| [Ma1Linh](https://github.com/Ma1Linh) | So sánh thuật toán, chọn ngưỡng |

Muốn đóng góp, đọc [CONTRIBUTING.md](CONTRIBUTING.md). Lịch sử thay đổi ở [CHANGELOG.md](CHANGELOG.md). Báo lỗ hổng theo [SECURITY.md](SECURITY.md).

## Giấy phép

Mã nguồn theo giấy phép **MIT**, xem [LICENSE](LICENSE). Giấy phép này chỉ áp dụng cho mã nguồn. Dữ liệu theo điều khoản của từng nguồn, xem [data/README.md](data/README.md). Dữ liệu gốc không đưa lên repo, bản đã xử lý và nén nằm trong `data/processed/`.
