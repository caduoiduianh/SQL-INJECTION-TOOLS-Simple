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
Tấn công không phải SQLi (XSS, ...) nằm riêng ở `other_attack.jsonl`, không vào train/val/test.

## Nguồn
| Nguồn | Cách lấy | Đặt vào | Ghi chú |
|---|---|---|---|
| CSIC 2010 | https://www.tic.itefi.csic.es/dataset/ | `data/raw/csic2010/*.txt` | 72.000 bình thường, 25.065 bất thường. SQLi trong nhóm bất thường tách bằng luật (`label_tier=heuristic`) |
| SR-BH 2020 | file `data_capec_multilabel.csv` | `data/raw/srbh2020/` | Request WordPress, nhãn CAPEC; nguồn khó nhất |
| HttpParamsDataset | `git clone https://github.com/Morzeux/HttpParamsDataset` | `data/raw/HttpParamsDataset/` | Dùng `payload_full.csv`. Quá dễ, đừng tin điểm số riêng của nguồn này |
| hardneg (tự sinh) | tham số `--hardneg` | (không cần file) | Request bình thường trông giống tấn công: O'Brien, tiếng Việt, `drop shipping`, câu hỏi về SQL |
| Payload công khai | SecLists, PayloadsAllTheThings | `data/raw/payloads/*.txt` | Chỉ dùng làm **tập test nguồn khác** |

**Việc phải làm khi tải:** đọc điều khoản sử dụng của từng nguồn, ghi link và giấy phép vào bảng dưới.

| Nguồn | Link | Giấy phép / điều khoản |
|---|---|---|
| CSIC 2010 | https://www.tic.itefi.csic.es/dataset/ | _(chưa ghi)_ |
| SR-BH 2020 | _(chưa ghi)_ | _(chưa ghi)_ |
| HttpParamsDataset | https://github.com/Morzeux/HttpParamsDataset | _(chưa ghi)_ |
| Payload công khai | _(chưa ghi)_ | _(chưa ghi)_ |

## Dựng dữ liệu
```bash
export PYTHONPATH=src            # fish: set -x PYTHONPATH src
python -m sqlidata.build \
    --csic-dir   data/raw/csic2010 \
    --httpparams data/raw/HttpParamsDataset/payload_full.csv \
    --srbh       data/raw/srbh2020/data_capec_multilabel.csv \
    --hardneg 4000 \
    --out data/processed
python -m sqlidata.audit --dir data/processed                    # kiểm tra rò rỉ và tương quan giả
python -m sqli.data external --payloads data/raw/payloads        # tập test nguồn khác (tùy chọn)
```
Nguồn nào chưa có thì bỏ tham số tương ứng. Chạy lại ra đúng SHA-256 (ghi trong `manifest.json`).
Đủ 3 nguồn với trần mặc định cần vài GB RAM và chạy khá lâu (loại trùng gần đúng bằng MinHash).

## Đã kiểm chứng trên file thật (17/12/2026, chỉ CSIC + hardneg)
- Bộ đọc CSIC ra đúng 36.000 + 36.000 bình thường và 25.065 bất thường (214 request hỏng đường dẫn bị bỏ).
- Sau loại trùng: 16.847 bình thường, **1.482 SQLi** (trong đó 125 cú dò `'INJECTED_PARAM`, đã chốt tính là SQLi),
  11.805 tấn công khác; hardneg giữ đủ 3.050 mẫu.
- Điểm gần 100% trên CSIC **không đáng tin**: nhãn SQLi của CSIC do luật gán, mô hình dễ học lại chính luật đó.
  Kết quả để báo cáo phải dựa trên SR-BH, tập test nguồn khác và tập vàng gán tay.
