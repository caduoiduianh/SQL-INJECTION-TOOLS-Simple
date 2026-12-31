# R1 - Khối Dữ liệu (SQLi trong HTTP request bằng ML · PUS2027-FIS60)

## Chạy

```bash
pip install datasketch scikit-learn pandas
git clone --depth 1 https://github.com/Morzeux/HttpParamsDataset.git data/raw/HttpParamsDataset
# CSIC 2010 -> data/raw/csic2010/*.txt   ·   SR-BH 2020 -> data/raw/srbh2020/data_capec_multilabel.csv

export PYTHONPATH=src
python -m sqlidata.build \
    --httpparams data/raw/HttpParamsDataset/payload_full.csv \
    --csic-dir   data/raw/csic2010 \
    --srbh       data/raw/srbh2020/data_capec_multilabel.csv \
    --hardneg 6000 --sqli-aug 2000 --loc-srbh \
    --out data/processed
python -m sqlidata.audit --dir data/processed
python -m pytest -q tests/sqlidata
```

Dùng `payload_full.csv`, KHÔNG dùng `payload_train.csv`: nhóm tự chia tập theo cụm, dùng phần chia sẵn của tác giả sẽ mất mẫu và lệch cách chia.
Trần số mẫu: `--cap-benign/--cap-sqli/--cap-other` (mặc định 60000/60000/20000 mỗi nguồn csic2010 và srbh2020; 0 = không trần). Mọi trần ghi vào `manifest.json`.
Build tất định: chạy lại ra đúng SHA-256 (đã kiểm tra).

## Cấu trúc

```
src/sqlidata/
  schema.py            # Sample + validate + JSONL + SHA-256  (HỢP ĐỒNG với R2/R3/R4); label_tier: auto | heuristic | gold
  rawhttp.py           # dựng/tách request thô (query/body/cookie lưu nguyên văn, chưa giải mã)
  adapters/httpparams.py   # giá trị tham số -> cấy vào khuôn request (khuôn độc lập với nhãn)
  adapters/csic2010.py     # request thô; anomalous tách SQLi bằng labelers.py (label_tier = heuristic)
  adapters/srbh2020.py     # CSV ~907K dòng, đọc theo chunk + reservoir sampling; nhãn từ cột CAPEC
  labelers.py          # regex tách SQLi cho CSIC anomalous (CÓ VÒNG TRÒN với đối chứng luật, xem docstring)
  scrub.py             # xóa dấu vân tay nguồn: Host, User-Agent, header phụ, giá trị cookie phiên
  sampling.py          # lấy mẫu có seed theo nhãn
  dedup.py             # trùng chính xác + MinHash + gom cụm (bỏ qua cookie phiên)
  split.py             # 60/20/20 theo cụm, phân tầng
  build.py             # một lệnh dựng dataset
  audit.py             # rò rỉ + tương quan giả
tests/                 # test_basic.py, test_adapters.py + fixtures (mẫu thật nhóm dán + vài ca biên tự tạo)
docs/du-lieu/quy_tac_gan_nhan.md
docs/du-lieu/data_card.md
```

## Quy tắc không phá
- Không dùng CRS/libinjection để gán nhãn tập vàng.
- Không cân bằng nhân tạo tập test. Test chỉ chạm một lần (R2/R4).
- Đổi schema sau khi chốt = làm lại khối dữ liệu.
