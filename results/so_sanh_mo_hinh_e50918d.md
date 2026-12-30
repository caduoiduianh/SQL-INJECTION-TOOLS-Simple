# So sánh mô hình và đặc trưng (#11)

Nháp cho phần 5 của báo cáo. Mọi số đo trên **validation** (15.016 request bình thường, 10.877 request SQLi), ngưỡng cũng chọn trên validation với FPR ≤ 2% ở từng nguồn. Đây là số để chọn mô hình, **không phải kết quả cuối**. Kết quả cuối lấy từ test.

Mỗi cấu hình chạy 5 seed (42, 1, 2, 3, 4). LogReg và LinearSVM cho kết quả giống nhau ở mọi seed.

## So sánh bốn mô hình

![Báo nhầm và bỏ sót của bốn mô hình](bieu_do_mo_hinh_e50918d.png)

- XGBoost báo nhầm trung bình 79,6 request, LogReg 76. Chênh lệch nhỏ hơn mức dao động giữa các seed của XGBoost (67 đến 98), nên chưa kết luận được mô hình nào báo nhầm ít hơn.
- XGBoost bỏ sót trung bình 19,2 request, LogReg 70. Khoảng cách này giữ ở cả 5 seed.
- LinearSVM bỏ sót 18, ngang XGBoost, nhưng báo nhầm nhiều hơn khoảng 13 request. LinearSVM huấn luyện mất khoảng 1 phút, XGBoost khoảng 9 phút.
- Random Forest kém hơn XGBoost ở cả hai chỉ số.

Nhóm chọn XGBoost (quyết định #30). Tiêu chí ban đầu là recall từ 99% trở lên và lấy FPR thấp nhất. Theo đúng câu chữ thì LogReg đứng đầu. Nhóm bổ sung quy tắc xét recall khi chênh lệch FPR quá nhỏ, sau khi xem validation và trước khi chấm test.

## So sánh các nhóm đặc trưng

![Báo nhầm và bỏ sót của XGBoost theo nhóm đặc trưng](bieu_do_dac_trung_e50918d.png)

- Riêng nhóm A (đếm dấu hiệu) bỏ sót 944 request, gần 9% số SQLi.
- Thêm A vào B giảm cả báo nhầm (85,8 xuống 70,4) lẫn bỏ sót (46,8 xuống 29,8).
- Trên validation, ABC + bổ sung không hơn AB rõ rệt: F1 là 99,55% và 99,54%, bỏ sót ít hơn 11 request nhưng báo nhầm nhiều hơn 9.
- ABC được chọn nhờ bộ stress (quyết định #27). Trên nửa để dành, recall tăng từ 89,8% lên 95,6%, FPR tăng từ 2,06% lên 2,27%. Số liệu ở `thu_nhom_c_chot_025daeb.csv`.
- ABC + bổ sung khác AB ở hai điểm: thêm nhóm đặc trưng C và thêm 12.000 mẫu bổ sung khi huấn luyện. Hai biểu đồ không tách riêng tác dụng của từng điểm, xem `thu_nhom_c_025daeb.csv`.

## Bảng đầy đủ

Trung bình ± độ lệch chuẩn của 5 seed. Bộ luật cơ sở (không học máy) đạt recall 62,41%, FPR 0,01%.

| Đặc trưng | Mô hình | Báo nhầm (TB) | Bỏ sót (TB) | FPR | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|
| A | LogReg | 51,0 | 3108,0 | 0,34% ± 0,00 | 71,43% ± 0,00 | 83,10% ± 0,00 |
| A | LinearSVM | 51,0 | 3751,0 | 0,34% ± 0,00 | 65,51% ± 0,00 | 78,94% ± 0,00 |
| A | Random Forest | 33,4 | 1251,0 | 0,22% ± 0,01 | 88,50% ± 0,35 | 93,75% ± 0,19 |
| A | XGBoost | 40,2 | 944,0 | 0,27% ± 0,02 | 91,32% ± 0,12 | 95,28% ± 0,05 |
| B | LogReg | 149,0 | 369,0 | 0,99% ± 0,00 | 96,61% ± 0,00 | 97,59% ± 0,00 |
| B | LinearSVM | 158,0 | 60,0 | 1,05% ± 0,00 | 99,45% ± 0,00 | 99,00% ± 0,00 |
| B | Random Forest | 147,4 | 254,8 | 0,98% ± 0,01 | 97,66% ± 0,08 | 98,14% ± 0,04 |
| B | XGBoost | 85,8 | 46,8 | 0,57% ± 0,04 | 99,57% ± 0,04 | 99,39% ± 0,01 |
| AB | LogReg | 68,0 | 415,0 | 0,45% ± 0,00 | 96,18% ± 0,00 | 97,74% ± 0,00 |
| AB | LinearSVM | 69,0 | 86,0 | 0,46% ± 0,00 | 99,21% ± 0,00 | 99,29% ± 0,00 |
| AB | Random Forest | 148,0 | 207,4 | 0,99% ± 0,02 | 98,09% ± 0,11 | 98,36% ± 0,05 |
| AB | XGBoost | 70,4 | 29,8 | 0,47% ± 0,04 | 99,73% ± 0,02 | 99,54% ± 0,02 |
| ABC + bổ sung | LogReg | 76,0 | 70,0 | 0,51% ± 0,00 | 99,36% ± 0,00 | 99,33% ± 0,00 |
| ABC + bổ sung | LinearSVM | 93,0 | 18,0 | 0,62% ± 0,00 | 99,83% ± 0,00 | 99,49% ± 0,00 |
| ABC + bổ sung | Random Forest | 145,0 | 81,2 | 0,97% ± 0,01 | 99,25% ± 0,06 | 98,96% ± 0,03 |
| ABC + bổ sung | XGBoost | 79,6 | 19,2 | 0,53% ± 0,08 | 99,82% ± 0,02 | 99,55% ± 0,05 |

## Vẽ lại

`python scripts/ve_so_sanh.py` đọc ba file `compare_val_*.csv` và vẽ lại hai biểu đồ, không huấn luyện.
