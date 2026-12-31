# Đọc kết quả chấm cuối (#12)

Nháp cho phần 7 và 8 của báo cáo. Số liệu gốc: [`ket_qua_cuoi_6f9ad1e.md`](ket_qua_cuoi_6f9ad1e.md). Test được chấm **một lần** ngày 31/12/2026, mô hình `xgb_cuoi_96916ed.joblib`, ngưỡng 8,65%. Sau lần chấm này không chỉnh ngưỡng, không huấn luyện lại.

## Kết quả chính

| Chỉ số trên test (25.932 request) | Kết quả | Khoảng tin cậy 95% | Mục tiêu | Đạt |
|---|---:|---|---|---|
| Recall | 99,75% | 99,64% – 99,83% | ≥ 95% | Có |
| F1 | 0,9914 | | ≥ 0,95 | Có |
| FPR | 1,08% | 0,92% – 1,25% | ≤ 2% | Có |

Mô hình bỏ sót 27 trên 10.874 mẫu nhãn SQLi và báo nhầm 162 trên 15.058 mẫu nhãn 0. FPR trên test cao gần gấp đôi validation (0,56%), vì ngưỡng được chọn trên chính validation.

155 trong 162 lượt báo nhầm đến từ SR-BH. Riêng nguồn này FPR là 2,02%, hơi vượt mức 2%.

## Điểm yếu lớn nhất: báo tấn công khác thành SQLi

Tập vàng do hai người gán (kappa 0,739, chưa đạt 0,8), 52 mẫu lệch do AI phân xử, xem [phân xử tập vàng](tap_vang_phan_xu.md).

| Trên tập vàng (300 mẫu khó) | Kết quả |
|---|---:|
| Recall | 100% (158/158), khoảng tin cậy từ 97,6% |
| FPR | **30,3%** (43/142), khoảng tin cậy 23,3% – 38,3% |

42 trong 43 lượt báo nhầm nằm ở SR-BH, đúng bằng số mẫu SR-BH mà nguồn ghi là SQLi còn tập vàng ghi là không phải: 30 mẫu tấn công khác (ShellShock, SSI, chèn mã PHP...) và 12 mẫu nhiễu máy quét. Nhãn SQLi của SR-BH rộng hơn định nghĩa của nhóm, nên mô hình học theo cách hiểu rộng đó.

FPR này **không** đại diện cho lưu lượng thường. Tập vàng được chọn có chủ đích từ ca khó, một nửa số mẫu không phải SQLi là request SR-BH do máy quét tạo ra. Trên 72 mẫu bình thường của ba nguồn còn lại, mô hình báo nhầm 1.

## Nếu tính theo cách khắt khe

934 mẫu nhãn SQLi của SR-BH trong test chỉ có dấu hiệu tấn công khác (đếm bằng biểu thức chính quy). Mô hình báo SQLi 918 mẫu trong số đó.

| Cách tính 934 mẫu này | Recall | F1 | FPR |
|---|---:|---:|---:|
| Giữ nhãn nguồn (kết quả chính) | 99,75% | 0,9914 | 1,08% |
| Bỏ khỏi test | 99,89% | 0,9914 | 1,08% |
| Coi là không phải SQLi | 99,89% | 0,9479 | **6,75%** |

Quy tắc của nhóm loại tấn công khác ra khỏi train và test, nên dòng thứ hai sát quy tắc nhất. Dòng thứ ba cho biết điều xảy ra khi công cụ gặp nhiều tấn công không phải SQLi: F1 và FPR không còn đạt mục tiêu.

## Các tập khác

- **External** (3.538 request từ nguồn không dùng để huấn luyện): recall 97,34%, FPR 0%.
- **Stress** (97.000 request, không tính nhóm câu SQL hợp lệ): recall 95,40%, FPR 2,43%. Một nửa bộ này đã được xem khi chọn cấu hình, nên không phải số độc lập.
- **Nhóm yếu trong stress:** `khac` bắt được 81,2%, `stacked` 81,4% (253/311). Báo nhầm 27,4% ở `ky_hieu` và 87,6% ở câu SQL hợp lệ.

## Câu kết luận nên dùng

> Trên tập test giữ riêng, mô hình đạt cả ba mục tiêu. Kết quả này phụ thuộc nhãn của SR-BH. Đối chiếu gán tay cho thấy mô hình thường xếp một số loại tấn công khác vào SQLi, nên cảnh báo cần được người phân tích kiểm tra lại.

Không nên viết "mô hình chỉ báo nhầm 1%" mà không nhắc tới giới hạn này.
