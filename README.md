# Công cụ phát hiện SQL Injection bằng học máy

[![CI](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/actions/workflows/ci.yml/badge.svg)](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/caduoiduianh/SQL-INJECTION-TOOLS-Simple?label=release)](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
![Status: research tool](https://img.shields.io/badge/status-research%20tool-orange)

Dán một HTTP request hoặc tải lên một file log. Công cụ cho biết request nào có dấu hiệu SQL Injection, mức độ nghi ngờ và đoạn nào đáng ngờ.

**Xem nhanh:** [Bài toán](#bài-toán-nghiên-cứu) · [Có gì](#có-gì) · [Ví dụ](#ví-dụ) · [Kết quả](#kết-quả) · [Chạy công cụ](#chạy-công-cụ) · [Cách hoạt động](#cách-hoạt-động) · [Giới hạn](#giới-hạn) · [Quyền riêng tư](#quyền-riêng-tư) · [Trong repo](#trong-repo) · [Nhóm](#nhóm-thực-hiện) · [Trích dẫn](#trích-dẫn)

## Bài toán nghiên cứu

Đề tài: **Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng ML.**

**Vấn đề từ đâu.** Nhiều website ghép thẳng dữ liệu người dùng gửi lên vào câu lệnh SQL. Kẻ tấn công lợi dụng chỗ đó để chèn thêm lệnh, từ đó đăng nhập trái phép, đọc trộm hoặc xóa dữ liệu. Đây là SQL Injection, thuộc nhóm lỗi Injection trong [OWASP Top 10](https://owasp.org/www-project-top-ten/). Dấu vết của nó nằm ngay trong HTTP request: đường dẫn, tham số, body và cookie.

**Vì sao khó phát hiện.** Cách quen thuộc là viết sẵn luật để tìm các mẫu như `OR 1=1` hay `UNION SELECT`. Cách này gặp hai khó khăn:

- **Dễ bỏ sót:** kẻ tấn công mã hóa nhiều lớp, chèn chú thích vào giữa từ khóa hoặc đổi cách viết. Bộ luật cơ sở của nhóm chỉ bắt được 62,41% số SQLi trên tập validation.
- **Dễ báo nhầm khi nới luật:** tên `O'Brien`, câu tìm kiếm có chữ "select" hay mật khẩu nhiều ký hiệu trông cũng giống tấn công. Nới luật tới mức FPR 2%, bộ luật vẫn chỉ bắt được 73,72%.

**Cách giải quyết.** Thay vì viết luật bằng tay, nhóm cho mô hình học từ 78.059 request đã gán nhãn:

| Khó khăn | Biện pháp |
|---|---|
| Tấn công bị mã hóa, đổi cách viết | Giải mã nhiều lớp, rồi học cả cụm ký tự lẫn thứ tự loại từ thay vì tìm mẫu cố định |
| Báo nhầm dữ liệu bình thường trông giống tấn công | Thêm mẫu bình thường khó khi huấn luyện, chọn ngưỡng giữ FPR ≤ 2% ở từng nguồn |
| Chưa biết thuật toán nào hợp | So sánh 4 thuật toán × 4 nhóm đặc trưng trên 5 seed |
| Kết quả đẹp nhưng có thể không đáng tin | Giữ riêng tập test chấm một lần, thử thêm nguồn dữ liệu lạ, 100.000 request khó và 300 mẫu gán tay |

**Rút ra được gì.**

1. Học máy vượt xa bộ luật cơ sở của nhóm: trên cùng tập validation, mô hình bắt được **99,84%** với FPR 0,56%.
2. Chỉ đếm dấu hiệu là chưa đủ (91,32%). Thêm cụm ký tự và thứ tự loại từ đưa recall lên **99,82%**, trung bình 5 seed.
3. Chất lượng nhãn quyết định giới hạn của mô hình. Kiểm tra bằng tay cho thấy một nguồn dữ liệu công khai gán nhãn SQLi quá rộng, khiến mô hình xếp cả tấn công loại khác vào SQLi.

## Có gì

**Dành cho:** người học và nghiên cứu an toàn web, người cần rà nhanh một file request để tìm dấu hiệu SQL Injection. Đây là công cụ hỗ trợ phân tích, không phải tường lửa chặn tấn công.

![Giao diện phát hiện SQL Injection](docs/anh/app_1_phat_hien_sqli.png)

| Chức năng | Chi tiết |
|---|---|
| **Kiểm tra một request** | Dán request hoặc chọn một trong 7 mẫu có sẵn |
| **Quét file log** | File `.txt`, `.log`, `.csv`, tối đa 500 request mỗi lần |
| **Giải thích cảnh báo** | Điểm nghi ngờ, mức cảnh báo, tô sáng đoạn đáng ngờ và liệt kê dấu hiệu |
| **Chỉnh ngưỡng** | Kéo thanh ngưỡng để bắt nhiều hơn hoặc báo nhầm ít hơn |
| **Xuất kết quả** | Lọc request bị cảnh báo, tải bảng CSV mở được bằng Excel |

<details>
<summary>Xem ảnh màn hình quét file log</summary>

![Kết quả quét file log](docs/anh/app_2_file_log.png)

</details>

## Ví dụ

**Đầu vào:**

```http
GET /products?id=1%20UNION%20SELECT%20username,password%20FROM%20users-- HTTP/1.1
Host: shop.example.com
```

**Đầu ra:**

| Điểm nghi ngờ | Ngưỡng | Mức | Dấu hiệu tìm thấy |
|---:|---:|---|---|
| 100% | 8,65% | **Cao** | Từ khóa SQL mạnh (2), từ khóa SQL thông thường (1), `union select` (1), ký tự comment SQL (1) |

<details>
<summary>Định dạng file TXT, LOG, CSV</summary>

**`.txt` và `.log`:** mỗi request bắt đầu bằng dòng `PHƯƠNG_THỨC đường-dẫn HTTP/1.1`. Công cụ tự tách theo dòng đó:

```http
GET /search?q=ao+khoac&page=2 HTTP/1.1
Host: shop.example.com

POST /login HTTP/1.1
Host: shop.example.com
Content-Type: application/x-www-form-urlencoded

username=admin%27--&password=x
```

Nếu file không có dòng nào như vậy, mỗi dòng được coi là một request hoặc một payload.

**`.csv`:** phải có cột tên `request`, mỗi hàng là một request:

```csv
request
"GET /search?q=ao+khoac HTTP/1.1"
"GET /item?id=1%27%20OR%201=1-- HTTP/1.1"
```

**Chưa hỗ trợ access log của Apache hay Nginx.** Dòng log kiểu đó chứa địa chỉ IP, ngày giờ và dấu nháy ngoài request, nên nhóm chưa kiểm chứng độ chính xác. Hãy tách riêng phần request trước khi tải lên.

</details>

## Kết quả

Mô hình phát hành được chấm một lần trên 25.932 request giữ riêng, không dùng khi huấn luyện:

| | Đạt được | Mục tiêu |
|---|---:|---:|
| **Recall** (bắt được bao nhiêu phần tấn công) | **99,75%** | ≥ 95% |
| **F1** | **99,14%** | ≥ 95% |
| **FPR** (báo nhầm bao nhiêu phần request bình thường) | **1,08%** | ≤ 2% |

> **Đọc kèm lưu ý này:** mô hình hay xếp tấn công loại khác (ShellShock, SSI...) vào SQLi. Trên 300 mẫu khó gán tay, tỷ lệ báo nhầm là 30,28%, gần như toàn bộ từ nhóm này và nhiễu máy quét. Xem [phân tích kết quả](results/phan_tich_ket_qua_cuoi_6f9ad1e.md).

<details>
<summary>Ma trận nhầm lẫn và khoảng tin cậy</summary>

| Trên test | Công cụ báo SQLi | Công cụ báo bình thường |
|---|---:|---:|
| **Nhãn SQLi** (10.874) | 10.847 đúng | 27 bỏ sót |
| **Nhãn bình thường** (15.058) | 162 báo nhầm | 14.896 đúng |

| Chỉ số | Giá trị | Khoảng tin cậy 95% (Wilson) |
|---|---:|---|
| Recall | 99,75% | 99,64% – 99,83% |
| FPR | 1,08% | 0,92% – 1,25% |
| Precision | 98,53% | |
| ROC-AUC | 0,9999 | |

Số gốc: [ket_qua_cuoi_6f9ad1e.md](results/ket_qua_cuoi_6f9ad1e.md).

</details>

<details>
<summary>Kết quả trên các tập khác và so sánh mô hình</summary>

| Tập | Recall | F1 | FPR | Ghi chú |
|---|---:|---:|---:|---|
| **Test** | **99,75%** | **99,14%** | **1,08%** | Kết quả chính thức |
| External | 97,34% | 98,65% | 0% | 3.538 request từ nguồn không dùng để huấn luyện |
| Tập vàng | 100% | 88,02% | 30,28% | 300 mẫu khó, hai người gán tay (kappa 0,739), 52 mẫu lệch do AI [phân xử](results/tap_vang_phan_xu.md) |
| Validation | 99,84% | 99,54% | 0,56% | Dùng để chọn mô hình và ngưỡng |
| Stress, nửa để dành | 95,56% | | 2,27% | Request sinh theo khuôn khó. FPR không tính nhóm câu SQL hợp lệ |

Nếu coi 934 mẫu SR-BH nghi là tấn công khác thành "không phải SQLi" thì FPR trên test là 6,75%.

Nhóm so sánh bốn thuật toán trên 5 seed. Bộ luật cơ sở không dùng học máy chỉ bắt được 62,41% số SQLi trên cùng tập validation.

![So sánh bốn mô hình](results/bieu_do_mo_hinh_e50918d.png)

Lý do chọn XGBoost: [so sánh mô hình](results/so_sanh_mo_hinh_e50918d.md).

</details>

## Chạy công cụ

Cần Python 3.12 trở lên. Đã có mã nguồn thì chỉ cần tải thêm: **[Tải mô hình v1.0.0](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases/download/v1.0.0/xgb_cuoi_96916ed.joblib)** (1,6 MB).

**1. Tải mã nguồn và cài thư viện**

```bash
git clone https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git
cd SQL-INJECTION-TOOLS-Simple
python -m venv .venv
source .venv/bin/activate              # fish: source .venv/bin/activate.fish
pip install -r requirements-v1.txt
```

**2. Tải mô hình** từ trang [Releases](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases)

```bash
curl -L -o models/xgb_sqli.joblib https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases/download/v1.0.0/xgb_cuoi_96916ed.joblib
sha256sum models/xgb_sqli.joblib       # phải khớp mã trong models/README.md
```

**3. Mở giao diện** tại `http://localhost:8501`

```bash
streamlit run app/streamlit_app.py
```

Đầu trang phải ghi **XGBoost (ABC compact)**. Nếu hiện "Chế độ Baseline" thì app chưa tìm thấy file mô hình, xem lại bước 2.

**4. Thử nhanh:** bấm các mẫu có sẵn, kết quả phải gần như sau:

| Mẫu | Điểm | Mức |
|---|---:|---|
| Bình thường | 0% | Bình thường |
| Tên có dấu nháy | 0% | Bình thường |
| UNION SELECT | 100% | Cao |
| Mẫu khó | 95% | Cao |

<details>
<summary>Dùng Windows (PowerShell)</summary>

```powershell
git clone https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple.git
cd SQL-INJECTION-TOOLS-Simple
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-v1.txt
Invoke-WebRequest https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases/download/v1.0.0/xgb_cuoi_96916ed.joblib -OutFile models\xgb_sqli.joblib
Get-FileHash models\xgb_sqli.joblib
streamlit run app\streamlit_app.py
```

</details>

<details>
<summary>Lỗi thường gặp</summary>

| Hiện tượng | Cách xử lý |
|---|---|
| App báo "Chế độ Baseline" | Chưa có `models/xgb_sqli.joblib`. Kiểm tra tên file và thư mục, app tự nhận lại sau vài giây |
| `pip` báo không tìm thấy phiên bản phù hợp | Python cũ hơn 3.12. Kiểm tra bằng `python --version` |
| Cảnh báo `InconsistentVersionWarning` hoặc lỗi khi nạp mô hình | Sai phiên bản thư viện. Cài lại bằng `pip install -r requirements-v1.txt` |
| PowerShell không cho chạy `Activate.ps1` | Chạy `Set-ExecutionPolicy -Scope Process RemoteSigned` rồi thử lại |
| Cổng 8501 đang bận | `streamlit run app/streamlit_app.py --server.port 8502` |
| "File CSV phải có cột 'request'" | Đổi tên cột chứa request thành `request` |
| `No module named 'sqli'` khi huấn luyện | Chưa đặt `PYTHONPATH=src` |

</details>

<details>
<summary>Huấn luyện lại và kiểm tra mã nguồn</summary>

```bash
export PYTHONPATH=src                  # fish: set -gx PYTHONPATH src
xz -dk data/processed/train.jsonl.xz data/processed/val.jsonl.xz data/processed/test.jsonl.xz
python -m sqli.train train-xgb --mode ABC --tfidf compact --bo-sung --chi-val --out models/xgb_moi.joblib

pip install ruff
ruff check src app scripts tests
python -m pytest -q
```

Giữ `--chi-val` để lệnh chỉ chấm validation. Tập test đã chấm xong, không dùng lại để chọn mô hình. Dựng lại dữ liệu từ nguồn gốc: xem [data/README.md](data/README.md).

</details>

## Cách hoạt động

```mermaid
flowchart LR
    A[HTTP request] --> B[Tách và giải mã<br/>đường dẫn, tham số,<br/>body, cookie]
    B --> C[Trích đặc trưng<br/>A, B, C]
    C --> D[XGBoost<br/>chấm điểm]
    D --> E{Điểm từ 8,65%<br/>trở lên?}
    E -->|Có| F[Cảnh báo và<br/>tô sáng đoạn nghi ngờ]
    E -->|Không| G[Bình thường]
```

**Điểm và ngưỡng.** Điểm nghi ngờ từ 0 đến 100% là đánh giá của mô hình, không phải xác suất tấn công thực tế.

| Điểm | Mức |
|---|---|
| Dưới 8,65% | Bình thường |
| Từ 8,65% đến dưới 75% | Trung bình |
| Từ 75% trở lên | Cao |

Ngưỡng 8,65% trông thấp vì mô hình cho hầu hết request bình thường điểm gần 0. Ngưỡng được chọn trên validation sao cho FPR không quá 2% ở từng nguồn dữ liệu. Kéo thanh ngưỡng xuống thì bắt được nhiều hơn nhưng báo nhầm nhiều hơn.

| Nhóm đặc trưng | Nhìn vào cái gì |
|---|---|
| **A** | Đếm dấu hiệu: dấu nháy, từ khóa SQL, chú thích... |
| **B** | Các cụm 2–5 ký tự liền nhau (TF-IDF) |
| **C** | Thứ tự loại từ: từ khóa, số, chữ, ký hiệu |

Dữ liệu huấn luyện lấy từ CSIC 2010, SR-BH 2020, HttpParams và mẫu tự sinh, 78.059 request. Chi tiết: [mô tả dữ liệu](docs/du-lieu/data_card.md), [mô tả đặc trưng](docs/dac-trung.md).

## Giới hạn

- **Chỉ phát hiện SQL Injection**, không xử lý XSS hay lỗ hổng khác, và không thay thế tường lửa ứng dụng web.
- **Tấn công loại khác** thường bị xếp thành SQLi. Hãy coi cảnh báo là dấu hiệu cần kiểm tra, không phải kết luận.
- **Dễ báo nhầm** với câu SQL hợp lệ do người dùng gửi, mật khẩu nhiều ký hiệu như `P@ss!'23#`, và đôi khi tên có dấu nháy.
- **Không kiểm tra header ngoài Cookie**, như User-Agent hay Referer.
- **Nhãn SR-BH có nhiễu:** khoảng 12% mẫu ghi là SQLi của nguồn này trong test trông như tấn công khác.

## Quyền riêng tư

HTTP request thật thường chứa mật khẩu, cookie phiên và thông tin cá nhân.

- Công cụ xử lý trên máy bạn, không lưu request ra đĩa và không gửi request đi nơi khác. File `.streamlit/config.toml` tắt thống kê sử dụng của Streamlit và chỉ cho máy đang chạy mở giao diện.
- **Công cụ không tự che dữ liệu nhạy cảm.** Hãy xóa hoặc thay mật khẩu, token, cookie phiên trước khi dán.
- **File CSV tải về chứa nội dung request đã giải mã.** Đừng chia sẻ khi chưa kiểm tra.
- Đừng dán request thật vào issue công khai.

## Trong repo

| Thư mục | Nội dung |
|---|---|
| [`app/`](app) | Giao diện Streamlit |
| [`src/sqli/`](src/sqli) | Tiền xử lý, đặc trưng, huấn luyện, chấm điểm |
| [`src/sqlidata/`](src/sqlidata) | Dựng dữ liệu: đọc nguồn, gán nhãn, loại trùng, chia tập |
| [`scripts/`](scripts) | Chấm mô hình cuối, chấm stress, gán tập vàng, vẽ biểu đồ |
| [`data/`](data/README.md) | Dữ liệu đã xử lý, tập external và stress |
| [`models/`](models/README.md) | Nơi đặt file mô hình tải về |
| [`results/`](results/README.md) | Toàn bộ kết quả thực nghiệm, có mục lục |
| [`docs/`](docs) | Mô tả dữ liệu, đặc trưng, checklist |
| [`tests/`](tests) | Kiểm thử tự động |

## Nhóm thực hiện

| Thành viên | Phụ trách |
|---|---|
| [caduoiduianh](https://github.com/caduoiduianh) (trưởng nhóm) | Mô hình cuối, tích hợp, kiểm thử |
| [ChauuLognn](https://github.com/ChauuLognn) | Dữ liệu, quy tắc gán nhãn, tập vàng |
| [luogcuog](https://github.com/luogcuog) | Đặc trưng, giao diện |
| [Ma1Linh](https://github.com/Ma1Linh) | So sánh thuật toán, chọn ngưỡng |

## Trích dẫn

> Nhóm SQL-INJECTION-TOOLS-Simple (2026). *SQL-INJECTION-TOOLS-Simple: công cụ phát hiện SQL Injection trong HTTP request bằng học máy* (v1.0.0). https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/releases/tag/v1.0.0

Trên GitHub, nút **Cite this repository** cho sẵn dạng BibTeX và APA. Dữ liệu cần trích dẫn riêng theo từng nguồn, xem [data/README.md](data/README.md).

## Đóng góp

Muốn đóng góp, đọc [CONTRIBUTING.md](CONTRIBUTING.md). Lịch sử thay đổi ở [CHANGELOG.md](CHANGELOG.md). Báo lỗ hổng theo [SECURITY.md](SECURITY.md).

## Giấy phép

Mã nguồn theo giấy phép **MIT**, xem [LICENSE](LICENSE). Giấy phép này chỉ áp dụng cho mã nguồn. Dữ liệu theo điều khoản của từng nguồn, xem [data/README.md](data/README.md). Dữ liệu gốc không đưa lên repo, bản đã xử lý và nén nằm trong `data/processed/`.
