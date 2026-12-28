# Kiểm tra nhánh Long ở bc06be7

Windows, Python 3.13, XGBoost 3.5.0, scikit-learn 1.10.0. Mã chạy từ nhánh long/r1-project-setup. Dữ liệu lấy từ commit 660a6ac, giải nén riêng trong .venv/check và đối chiếu SHA-256 của từng JSONL với manifest.

## Kết quả trên 26.555 request test

| Chế độ | Recall | F1 | FPR | Báo nhầm | Bỏ sót |
|---|---:|---:|---:|---:|---:|
| Luật 50% | 60,62% | 71,97% | 5,45% | 854 | 4.282 |
| XGBoost AB, ngưỡng validation 3,52011% | 99,84% | 97,91% | 2,84% | 446 | 17 |
| Cùng mô hình, ngưỡng giao diện 5% | 99,82% | 98,35% | 2,19% | 344 | 20 |

Mục tiêu FPR ≤ 2% chưa đạt. Tại ngưỡng validation, SR-BH chiếm 364 báo nhầm, hardneg 75, HttpParams 4 và CSIC 3. FPR riêng hardneg là 8,69%, SR-BH là 4,38%. Cần rà nhãn hai nguồn này và hiệu chỉnh trên validation, giữ test để đánh giá.

AppTest xác nhận giao diện tự tăng ngưỡng lên 5%. Khi chấm lại toàn bộ test bằng mô hình đã lưu, 105 dự đoán thay đổi, giảm 102 báo nhầm và tăng 3 bỏ sót. Log trống cũng gây lỗi trên mô hình này. Mô hình cùng kết quả nằm trong .venv/check/xgb.joblib, xgb.json và sources.json. Kết quả chỉ áp dụng cho dữ liệu đã kiểm tra, chưa đo trên nguồn độc lập bên ngoài.

## Các kiểm tra đã qua

- Ruff, pip check và 152 test pytest đều qua sau khi cài đủ thư viện.
- Bốn thuật toán chạy được với các nhóm A, B, AB trên data/sample. Kết quả ở .venv/check/compare.csv chỉ dùng để kiểm tra chương trình.
- Train có 79.694 dòng, validation có 26.561 dòng và test có 26.555 dòng. Không có giao nhau giữa các tập theo ID, group_id, request gốc hoặc normalize_text.

## Phát hiện có thể tái hiện

1. Bảng log và file CSV lấy từ cùng DataFrame chứa mật khẩu mẫu đã giải mã. Cần che trường nhạy cảm trước khi dựng bảng và xuất file. Xem app/streamlit_app.py dòng 105 và 117.
2. Dữ liệu mặc định data/processed trên máy chỉ gồm CSIC, hardneg và sqli_aug. Cần xác minh manifest khi train. Lệnh compare chỉ tạo bảng điểm. Nếu thiếu models/xgb_sqli.joblib, giao diện dùng luật ở ngưỡng 0,5. Trên test, luật bỏ sót 4.282 mẫu và báo nhầm 854 mẫu.
3. Trong src/sqli/evaluate.py, với nhãn [0,0,1,1], điểm [1,0.9,0.8,0.7] và giới hạn FPR bằng 0, hàm trả ngưỡng 1 dẫn tới FPR 50%. Bản vá #34 đã xử lý trường hợp này trên nhánh mặc định.
4. Bộ tách log đọc CSV hai dòng dữ liệu kèm tiêu đề thành ba request. Cần đọc cột request bằng bộ đọc CSV hỗ trợ trường nhiều dòng.
5. Có cảnh báo ngừng hỗ trợ liblinear và use_container_width. Cần kiểm tra trước khi nâng phiên bản thư viện.
6. Streamlit AppTest với XGBoost AB huấn luyện trên data/sample đọc được 7 request mẫu. Khi log chỉ chứa khoảng trắng, dòng 102 gọi chấm điểm danh sách rỗng và TfidfTransformer báo ValueError. Cần kiểm tra danh sách trước khi chấm.
7. Ngưỡng lưu trong demo.joblib bằng 0,985451 nhưng giao diện khởi tạo 0,95 do giới hạn và làm tròn ở dòng 58. Nên dùng chính xác ngưỡng đã lưu cho tới khi người dùng điều chỉnh.
8. Tiến trình huấn luyện AB với dữ liệu đầy đủ đạt đỉnh bộ nhớ làm việc khoảng 13,54 GiB và không báo tiến độ từng vòng. Nên ghi thời gian từng giai đoạn và cho phép cấu hình số luồng.
