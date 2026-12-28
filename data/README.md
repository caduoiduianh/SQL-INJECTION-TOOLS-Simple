# Dữ liệu

Dữ liệu thật được dựng bằng khối dữ liệu **`sqlidata`** (mã ở `src/sqlidata/`, tài liệu ở `docs/du-lieu/`).
Đọc trước: `docs/du-lieu/data_card.md` (mô tả dữ liệu) và `docs/du-lieu/quy_tac_gan_nhan.md` (quy tắc gán nhãn).

## Thư mục
| Thư mục | Nội dung | Commit lên Git? |
|---|---|---|
| `raw/` | File gốc tải về (CSIC 2010, SR-BH 2020, HttpParamsDataset, payload công khai) | **Không** |
| `processed/` | `train/val/test.jsonl`, `other_attack.jsonl`, `manifest.json` do `sqlidata.build` tạo; `test_external.csv` do `sqli.data external` tạo | **Không** |
| `sample/` | Dữ liệu GIẢ (csv) để chạy thử code | Có (nhỏ) |

Mỗi dòng JSONL là một request (schema ở `src/sqlidata/schema.py`): `raw` (request thô đã xóa dấu vân tay nguồn),
`label` (0 = bình thường, 1 = SQLi), `source`, `label_tier`, `attack_family`, `group_id`, `split`...
Mẫu nhãn -1 nằm riêng ở `other_attack.jsonl`, không vào train/val/test.
Riêng SR-BH có nhãn nguồn `000-Normal`, nhãn 0 được hiểu là “không phải SQLi” và có thể chứa tấn công khác.

## Dùng bản có sẵn

Lệnh huấn luyện và so sánh đọc trực tiếp ba file `.jsonl.xz` của nhóm.
Nếu đã có JSONL giải nén, chương trình ưu tiên file đó và đối chiếu SHA-256
với `manifest.json`. Khi mã băm khác, chuyển bản cũ sang thư mục sao lưu
riêng và chạy lại với đúng bộ nén. Cần đủ file JSONL khi chạy
`sqlidata.leakage_audit`, bao gồm `other_attack.jsonl` nếu muốn rà nhãn #5.

Khi chạy `compare --data data/processed`, chương trình ưu tiên
`test_external.jsonl` hoặc `test_external.csv` tự dựng trong cùng thư mục.
Nếu thiếu, chương trình dùng bản chung `data/external/test_external.csv`.
Giữ các phiếu và tập vàng riêng trong `data/gold/`. Không sao chép chúng
sang tập external.

## Nguồn
| Nguồn | Cách lấy | Đặt vào | Ghi chú |
|---|---|---|---|
| CSIC 2010 | https://www.tic.itefi.csic.es/dataset/ | `data/raw/csic2010/*.txt` | 72.000 bình thường, 25.065 bất thường. SQLi trong nhóm bất thường tách bằng luật (`label_tier=heuristic`) |
| SR-BH 2020 | file `data_capec_multilabel.csv` | `data/raw/srbh2020/` | Request WordPress, nhãn CAPEC; nguồn khó nhất |
| HttpParamsDataset | `git clone https://github.com/Morzeux/HttpParamsDataset` | `data/raw/HttpParamsDataset/` | Dùng `payload_full.csv`. Quá dễ, đừng tin điểm số riêng của nguồn này |
| hardneg (tự sinh) | tham số `--hardneg` | (không cần file) | Request bình thường trông giống tấn công: O'Brien, tên sách có 's và and/or, tiếng Việt chen or/--, ký hiệu, mật khẩu, giá trị mã hóa 2 lớp. KHÔNG có code SQL hợp lệ (giới hạn đã biết) |
| sqli_aug (tự sinh) | tham số `--sqli-aug` | (không cần file) | SQLi dò tìm còn thiếu trong nguồn: `ORDER BY n` / `GROUP BY n`, con số + dấu nháy (`21010456'`) |
| Payload công khai | SecLists (`Fuzzing/Databases/SQLi/`), PayloadsAllTheThings (`SQL Injection/Intruder/`) | `data/raw/payloads/{seclists,payloadsallthethings}/` | Chỉ dùng làm **tập test nguồn khác** (nhãn 1, bỏ `NoSQL.txt`) |
| Benign công khai | SecLists (`Usernames/`, `Discovery/Web-Content/`, không lấy `Fuzzing/`, `Passwords/`, SQL/XSS/inject) | `data/raw/benign/seclists/` | Nhãn 0 cho tập test nguồn khác (lấy mẫu cân bằng với nhãn 1) |

**Việc phải làm khi tải:** đọc điều khoản sử dụng của từng nguồn, ghi link và giấy phép vào bảng dưới.

| Nguồn | Link | Giấy phép / điều khoản |
|---|---|---|
| CSIC 2010 | [Trang dữ liệu gốc](https://www.tic.itefi.csic.es/dataset/); [DOI 10.23721/100/1478804](https://doi.org/10.23721/100/1478804) | Trang dữ liệu không nêu giấy phép mở hoặc điều khoản tái phân phối. Ghi giấy phép là **chưa xác định**; không phân phối lại file raw. Khi trích dẫn, dẫn Giménez, T. C., Villegas, A. P., & Marañón, G. Á. (2012), DOI ở cột Link. |
| SR-BH 2020 | https://doi.org/10.7910/DVN/OGOIXX (Harvard Dataverse, file `data_capec_multilabel.csv`) | CC0 1.0 (Public Domain Dedication) |
| HttpParamsDataset | https://github.com/Morzeux/HttpParamsDataset | MIT License |
| SecLists (SQLi) | https://github.com/danielmiessler/SecLists/tree/master/Fuzzing/Databases/SQLi (`Generic-BlindSQLi.fuzzdb.txt`, `Generic-SQLi.txt`, `MSSQL.fuzzdb.txt`, `MySQL.fuzzdb.txt`, `MySQL-SQLi-Login-Bypass.fuzzdb.txt`, `Oracle.fuzzdb.txt`, `quick-SQLi.txt`, `sqli.auth.bypass.txt`, `SQLi-Polyglots.txt`, `sqlmap-risk-classified/{Low,Medium,High}-Risk-Payloads/*.txt`) | MIT License (Copyright 2018 Daniel Miessler) |
| PayloadsAllTheThings (SQLi Intruder) | https://github.com/swisskyrepo/PayloadsAllTheThings/tree/master/SQL%20Injection/Intruder (`Auth_Bypass.txt`, `Auth_Bypass2.txt`, `FUZZDB_*.txt`, `Generic_ErrorBased.txt`, `Generic_Fuzz.txt`, `Generic_TimeBased.txt`, `Generic_UnionSelect.txt`, `payloads-sql-blind-*`, `SQL-Injection`, `SQLi_Polyglots.txt`) | MIT License (Copyright 2019 Swissky) |
| SecLists (Benign, commit `9e869e944d309a0e779d73be15ad9aae8797601f`) | `Usernames/Names/names.txt` (10.735 dòng), `Usernames/top-usernames-shortlist.txt` (17 dòng), `Discovery/Web-Content/common.txt` (4.751 dòng), `Discovery/Web-Content/burp-parameter-names.txt` (6.453 dòng) | MIT License (Copyright 2018 Daniel Miessler) |

## Dựng dữ liệu
```bash
export PYTHONPATH=src            # fish: set -x PYTHONPATH src
python -m sqlidata.build \
    --csic-dir   data/raw/csic2010 \
    --httpparams data/raw/HttpParamsDataset/payload_full.csv \
    --srbh       data/raw/srbh2020/data_capec_multilabel.csv \
    --hardneg 6000 --sqli-aug 2000 \
    --loc-srbh --out data/processed
python -m sqlidata.audit --dir data/processed                    # kiểm tra rò rỉ và tương quan giả
python -m sqli.data external --payloads data/raw/payloads --benign data/raw/benign --out data/processed/test_external.csv  # tập test nguồn khác (nhãn 1 + nhãn 0 cân bằng)
```
Nguồn nào chưa có thì bỏ tham số tương ứng. Chạy lại ra đúng SHA-256 (ghi trong `manifest.json`).
Đủ 3 nguồn với trần mặc định cần vài GB RAM và chạy khá lâu (loại trùng gần đúng bằng MinHash).

## Bộ lọc SR-BH (#6, quyết định #26)

Từ 22/12/2026, bản chính trên `main` là bản đã lọc: train 78.059, val 25.893, test 25.932 mẫu.
Muốn dựng lại bản trước khi lọc (79.694 / 26.561 / 26.555) thì bỏ `--loc-srbh` và đổi `--out` sang thư mục khác.
Số trước và sau khi lọc: `results/loc_srbh_6780a54.md`.

Cờ `--loc-srbh` mặc định tắt. Sau khi chia tập, chỉ tách mẫu SR-BH nhãn 0 thuộc nhóm
`giong_sqli` vào `srbh_nghi_sai_nhan.jsonl`, giữ nguyên nhãn, `split` và `group_id`.
Trong `manifest.json`, `loc_srbh.by_split` đếm cả hai nhóm theo tập. Chỉ `giong_sqli`
được tính vào `removed`. Nhóm `tan_cong_khac` vẫn thuộc nhãn 0. Nếu khớp cả hai,
ưu tiên `giong_sqli`. Mục `split` thống kê số mẫu còn lại.

## Đã kiểm chứng trên file thật (17/12/2026, chỉ CSIC + hardneg)
- Bộ đọc CSIC ra đúng 36.000 + 36.000 bình thường và 25.065 bất thường (214 request hỏng đường dẫn bị bỏ).
- Sau loại trùng: 16.847 bình thường, **1.482 SQLi** (trong đó 125 cú dò `'INJECTED_PARAM`, đã chốt tính là SQLi),
  11.805 tấn công khác; hardneg giữ đủ 3.050 mẫu.
- Điểm gần 100% trên CSIC **không đáng tin**: nhãn SQLi của CSIC do luật gán, mô hình dễ học lại chính luật đó.
  Kết quả để báo cáo phải dựa trên SR-BH, tập test nguồn khác và tập vàng gán tay.
