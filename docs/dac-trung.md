# Đặc trưng nhận diện SQL Injection trong HTTP request

**Issue #8 · Cường (luogcuog) · Bản phương pháp, chưa chốt cấu hình**

## Từ request tới dữ liệu đầu vào

Với HTTP request đầy đủ, `extract_target` lấy đường dẫn và tham số, thân yêu cầu và các cặp tên–giá trị trong Cookie. Các header còn lại không đi vào bộ đặc trưng. Đầu vào dạng đoạn văn bản cũng được hỗ trợ. `prepare` giải mã URL tối đa bốn lớp, tạo bản chữ thường và hai cách xử lý chú thích nội dòng. Bản n1 thay chú thích bằng khoảng trắng, bản n2 xóa chú thích để nối phần chữ hai bên.

## Nhóm A · 16 đặc trưng thủ công

Các cờ nhận giá trị 1 khi khớp mẫu, 0 khi không khớp. Một cờ riêng lẻ không đủ để kết luận một yêu cầu là tấn công.

| Tên trong mã | Cách tính và ý nghĩa |
|---|---|
| length | Số ký tự trong phần dữ liệu đã giải mã. |
| quote_count | Tổng số dấu nháy đơn và nháy kép, kể cả dấu trong tên riêng. |
| special_count | Đếm chấm phẩy, hai dấu ngoặc tròn, dấu nhỏ hơn, lớn hơn, gạch đứng và gạch chéo ngược. |
| strong_kw | Số lần gặp từ khóa SQL đặc trưng, lấy số lớn hơn giữa n1 và n2. |
| weak_kw | Số lần gặp từ khóa cũng phổ biến trong ngôn ngữ tự nhiên, lấy số lớn hơn giữa n1 và n2. |
| tautology | Cờ khớp dạng điều kiện so sánh cùng giá trị ở hai vế trên n1 hoặc n2. |
| union_select | Cờ khớp cấu trúc kết hợp kết quả truy vấn trên n1 hoặc n2. |
| time_based | Cờ khớp cú pháp liên quan đến trì hoãn thực thi trên n1 hoặc n2. |
| stacked | Cờ khớp dấu chấm phẩy theo sau bởi từ khóa mở đầu câu lệnh trên n1 hoặc n2. |
| info_schema | Cờ khớp tên danh mục hệ thống hoặc thông tin phiên bản trên n1 hoặc n2. |
| quote_comment | Cờ phát hiện dấu nháy gần ký hiệu mở chú thích trên bản chữ thường hoặc n1. |
| comment | Cờ phát hiện ký hiệu chú thích theo mẫu quy định trong patterns.py. |
| obf_comment | Cờ phát hiện chú thích nội dòng nằm giữa các chữ cái. |
| hex | Cờ phát hiện chuỗi bắt đầu bằng 0x với ít nhất sáu chữ số thập lục phân. |
| layers | Số vòng giải mã URL thực tế đã thực hiện, từ 0 đến 4. |
| entropy | Entropy Shannon của phân bố ký tự đã giải mã, tính theo bit, bằng 0 với chuỗi rỗng. |

## Vì sao A có thể báo nhầm?

Dấu nháy trong tên O'Brien và dấu nháy trong cú pháp SQL đều làm tăng quote_count. Mật khẩu hợp lệ cũng có thể làm tăng special_count và entropy. Các biến đếm bỏ qua vị trí của ký tự. Các cờ lưu việc khớp mẫu nhưng không lưu toàn bộ văn cảnh. Đây là giả thuyết cần kiểm chứng bằng kết quả validation và phân tích các ca báo nhầm.

## Nhóm B và AB

B dùng TF-IDF trên các cụm ký tự liên tiếp sau chuẩn hóa khoảng trắng và chữ thường. Khi hai bản xử lý chú thích khác nhau, bộ chuẩn hóa ghép cả hai vào đầu vào. Cụm ký tự giữ được một phần ngữ cảnh quanh dấu câu. AB nối A và B. Với Logistic Regression, nhóm A được chuẩn hóa bằng StandardScaler.

| Mã | Khoảng n-gram | Giới hạn số đặc trưng | min_df |
|---|---|---:|---:|
| base · mặc định | 2–5 | 50 000 | 2 |
| short | 1–3 | 20 000 | 1 |
| long | 3–6 | 100 000 | 5 |
| compact | 2–5 | 20 000 | 2 |

Chỉ cặp base và compact cô lập thay đổi của giới hạn số đặc trưng. Hai cấu hình còn lại thay đổi đồng thời nhiều tham số, nên không thể quy toàn bộ chênh lệch cho độ dài n-gram.

## Quy trình chọn cấu hình

Chạy A một lần và B, AB mỗi nhóm bốn cấu hình cho từng mô hình Logistic Regression và XGBoost. Chỉ học từ điển và huấn luyện trên train. Chọn ngưỡng trên validation theo hàm của dự án. Loại cấu hình có FPR thực đo vượt 2%. Ưu tiên recall cao nhất, sau đó FPR thấp hơn và F1 cao hơn nếu hòa. Chỉ dùng tập test sau khi nhóm khóa cấu hình.

Đọc kết quả từ `results/cuong_dactrung_<commit>.csv`. Đối chiếu `results/cuong_importance_<commit>.csv` theo model, mode và config. Hệ số Logistic Regression có dấu, độ quan trọng XGBoost không thể hiện chiều tác động. So sánh trong từng mô hình, không suy ra nguyên nhân của một dự đoán riêng lẻ từ độ quan trọng toàn cục. Các cụm ký tự được ghi theo chỉ số trong từ điển của chính cấu hình đó để tránh đưa nội dung request lên Git.

**Trạng thái** — Chưa có số liệu validation thật. Khi chạy xong, dùng bảng tự sinh từ CSV để bổ sung phương án chọn, đối chiếu A/B/AB và xếp hạng đặc trưng trước khi gửi PR.
