# Dữ liệu

## Thư mục
| Thư mục | Nội dung | Commit lên Git? |
|---|---|---|
| `raw/` | File gốc tải về (CSIC 2010, payload công khai) | Không |
| `processed/` | `train.csv`, `val.csv`, `test.csv` do `sqli.data prepare` tạo ra | Không |
| `external/` | Tập test từ nguồn khác (`test_external.csv`), cùng cột | Không |
| `sample/` | Dữ liệu GIẢ để chạy thử code | Có (nhỏ) |

Mọi file csv có 3 cột: `request` (request thô), `label` (0 = bình thường, 1 = SQLi), `source`.

## Nguồn dữ liệu (đã chốt)
1. **CSIC 2010 HTTP Dataset** (bắt buộc): https://www.tic.itefi.csic.es/dataset/
   Gồm khoảng 36.000 request bình thường để huấn luyện, 36.000 để test và hơn 25.000 request bất thường.
   Request bất thường có nhiều kiểu tấn công, KHÔNG chỉ SQLi: dự án chỉ giữ request SQLi rõ ràng,
   loại các kiểu khác.
2. **Danh sách payload SQLi công khai** (bắt buộc): SecLists, PayloadsAllTheThings, Kaggle...
   Mỗi dòng một payload.
3. **Dữ liệu tự tạo trong lab** (tùy chọn): web có lỗ hổng sẵn (DVWA) + sqlmap, ghi lại request.
   Chỉ tấn công hệ thống do chính mình dựng. Dùng làm `test_external.csv`.

**Việc phải làm trước khi dùng:** đọc điều khoản sử dụng trên trang tải, ghi link và giấy phép vào đây.

## Cách đặt file để `sqli.data prepare` chạy được
```
data/raw/normalTrafficTraining.txt      (tên có chữ "normal")
data/raw/normalTrafficTest.txt          (tên có chữ "normal")
data/raw/anomalousTrafficTest.txt       (tên có chữ "anomal")
data/raw/payloads/*.txt                 (mỗi dòng một payload SQLi)
```
Rồi chạy:
```bash
export PYTHONPATH=src
python -m sqli.data prepare --raw data/raw --out data/processed
```

## Chưa kiểm chứng (phải kiểm tra trên file thật)
- Code đọc file CSIC được viết theo mô tả phổ biến: mỗi request bắt đầu bằng dòng dạng
  `GET http://localhost:8080/... HTTP/1.1`, POST có body sau dòng trống. **Chưa thử trên file thật.**
  Nếu số request đọc ra lệch xa số liệu ở trên, sửa `split_requests` trong `src/sqli/preprocess.py`.
- File CSIC dùng mã hóa Latin-1; code đang đọc bằng `latin-1`.
- Bộ lọc "request bất thường nào là SQLi" (`looks_like_sqli` trong `src/sqli/data.py`) dùng luật.
  Phải **kiểm tay ít nhất vài chục mẫu** từ mỗi nhóm bị giữ / bị loại, để chắc nhãn đúng,
  tránh việc mô hình chỉ học lại chính luật dùng để gán nhãn.
