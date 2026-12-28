# Kiểm tra nhãn theo nguồn · #5

## Lượt bổ sung ngày 23/12/2026

Dựng lại bằng [lệnh của nhóm](../data/README.md) ở `f963700` với seed 42,
`--hardneg 6000 --sqli-aug 2000 --loc-srbh`. SHA-256 của cả 5 file khớp
[manifest PR #44](../data/processed/manifest.json). Train có 78.059 dòng,
val 25.893, test 25.932, other_attack 28.748 và nhóm tách riêng của SR-BH 2.926.
Quá trình dựng cảnh báo cụm lớn nhất chiếm 7,9% trước khi chia tập. Do đó số
mẫu từng nguồn có thể lệch giữa các tập.

**Rà sơ bộ bằng AI, chờ Long kiểm tay 150 mẫu.** Phần này xét dấu hiệu
SQLi theo [quy tắc nhóm](../docs/du-lieu/quy_tac_gan_nhan.md), không chạy
request và không sửa nhãn. Với CSIC chỉ xét khả năng luật bỏ sót SQLi.
Các tấn công khác như XSS vẫn thuộc nhóm ngoài phạm vi.

| Nguồn | Tập và nhãn | Tổng số | Số rà | Cần xem lại | Tỷ lệ trong mẫu | Cận trên 95% |
|---|---|---:|---:|---:|---:|---:|
| CSIC 2010 | other_attack, −1 | 10.737 | 50 | 2 | 4% | 12,06% |
| HttpParams | val, 1 | 2.555 | 50 | 0 | 0% | 5,82% |
| HttpParams | val, 0 | 3.901 | 50 | 0 | 0% | 5,82% |

Trong [bảng rà sơ bộ bằng AI](ra_ai_f09997a.csv), một trong hai ca cần phân xử được đánh dấu nghi SQLi. Tỷ lệ bất đồng sơ bộ với nhãn nguồn là 1/50 (2%, cận trên 95% là 9,14%). Bảng trên đếm cả hai ca cần rà lại. Chưa xác nhận luật bỏ sót và chưa sửa nhãn nguồn.

- `517decc4ff761cf6b9601fd007fbdc34e5d9b5ac` (trường `provincia`). Đuôi
  giống điều kiện luôn đúng nhưng từ nối dính liền tên tỉnh, không có dấu
  đóng chuỗi. Có thể là phép thử viết sai. AI nghiêng về 0. Trong ngữ cảnh trường văn bản,
  toàn bộ giá trị vẫn nằm trong chuỗi.
- `ac87f0dd13659a0a6ae642b546b479ee1c647d6d` (trường `nombre`). Hai dấu
  nháy tách một phần tên sản phẩm và có dấu trừ ở giữa. AI nghiêng về 1. Cần xét theo quy tắc
  SQL sai cú pháp, phân biệt toán tử có chủ ý với nhiễu trong tên sản phẩm.

Trong các mẫu khác có đoạn script, sửa cookie, dò tệp cũ, tên địa danh
có dấu nháy và ký tự lạ trong form. Không thấy đủ dấu hiệu SQLi độc lập.
HttpParams nhãn 1 có điều kiện, truy vấn con hoặc lệnh bổ sung. Nhãn 0 chủ
yếu là giá trị đơn, địa chỉ hoặc email. Chưa có ID HttpParams nghi sai.

Cận trên một phía theo Clopper–Pearson, xấp xỉ lấy mẫu nhị thức, được tính
riêng từng hàng cho **tỷ lệ bị đánh dấu cần xem lại**. Với 0/50, cận bằng
`1 − 0,05^(1/50)`. Bảng chưa đo tỷ lệ sai nhãn thật hoặc recall của luật.
Sau khi Long kiểm độc lập, cập nhật số ca xác nhận, ID và cận tương ứng.

## Cách lấy mẫu

Dùng Python 3.13, lọc đúng nguồn và nhãn trong từng file rồi sắp tăng theo
`id`. Lấy không hoàn lại bằng `random.Random(f"20261223:{source}:{label}").sample(pool, 50)`.
Ba seed là `20261223:csic2010:-1`, `20261223:httpparams:1` và
`20261223:httpparams:0`. Dùng val cho HttpParams để tách khỏi đợt gán vàng
trên test. Đã kiểm tra 150 ID khác nhau và không trùng 600 ID của #7.

## Kiểm tay và đối chiếu

Để tránh ảnh hưởng đến người gán, giữ phiếu gốc riêng với bảng AI. Từ gốc dự án chạy `python -m scripts.kiem_nhan check` để kiểm ID, nội dung và số nhãn đã điền. Nếu cần tạo lại, dùng `python -m scripts.kiem_nhan prepare --out data/gold/issue-5-moi` trên bản dựng đủ `val.jsonl` và `other_attack.jsonl`. Lệnh không ghi đè thư mục đã có.

Long mở `data/gold/issue-5/kiem_tra.csv` bằng [phiếu ngoại tuyến](../scripts/phieu.html), đánh dấu có dấu hiệu SQLi (1) hay không (0), lưu lại đúng tên. Chạy `python -m scripts.kiem_nhan score` sau khi hoàn tất. Chương trình lấy nhãn nguồn từ dữ liệu đã kiểm mã băm, quy ước −1 của CSIC tương ứng câu trả lời 0 cho riêng phép kiểm SQLi. Kết quả gồm số bất đồng, cận trên và ID cần phân xử. Không dùng đáp án AI thay phiếu kiểm tay.

## Đối chiếu với các lần rà trước

[Sổ kiểm tay và ID lịch sử](../docs/du-lieu/kiem_tay_nhan.md) lưu kết quả
gốc. Các dòng dưới đây thuộc phiên bản cũ, không gộp vào bảng trên.

| Nguồn | Đợt rà | Kết quả đã ghi |
|---|---|---|
| CSIC 2010 | 18/12 | 0/50 nghi sai ở mỗi nhãn 0 và 1 |
| HttpParams | 18/12, v0 | 0/50 nghi sai ở mỗi nhãn, đã lấy mẫu mới phía trên |
| SR-BH 2020 | 22/12, PR #33 | 2/50 nhãn 1 chỉ có ShellShock, 5/50 nhãn 0 có dấu hiệu SQLi |
| hardneg | 18/12 | 0/50 nghi sai ở nhãn 0, nguồn chỉ có lớp này |
| sqli_aug | 18/12 | 0/50 nghi sai ở nhãn 1 sau khi áp dụng quyết định #4 về backtick |

Cả 5 ID SR-BH nhãn 0 đã ghi ngày 22/12 đều có trong
`srbh_nghi_sai_nhan.jsonl` và không còn ở test. [Bộ lọc](loc_srbh_6780a54.md)
tách các mẫu này ra, giữ nguyên nhãn nguồn.
