# Dữ liệu và kiểm định chất lượng

Bản làm việc ngày 23/12/2026 trên nhánh Long, mã gốc `f09997a`. Số liệu lấy từ [manifest của PR #44](../data/processed/manifest.json), [kiểm tra metadata](audit_f09997a.json) và [kiểm tra trùng lặp](leakage_f09997a.json). Cả năm file JSONL khớp SHA-256 trong manifest. Nhóm chưa đóng băng dữ liệu.

## 1. Đơn vị gán nhãn và nguồn dữ liệu

Mỗi mẫu là một HTTP request. Người rà xét đường dẫn, tham số, nội dung thân và giá trị Cookie theo [quy tắc đã chốt](../docs/du-lieu/quy_tac_gan_nhan.md). Nhãn 1 chỉ dấu hiệu làm thay đổi cấu trúc truy vấn, kể cả trường hợp dò tìm. Với SQL sai cú pháp, người rà tìm ít nhất hai dấu hiệu độc lập hoặc áp dụng quy tắc dò tìm. Tên riêng có dấu nháy và câu văn có từ khóa SQL vẫn có thể là nhãn 0. Mã SQL hợp lệ cần ngữ cảnh ứng dụng để phân biệt, nên nhóm báo cáo riêng.

CSIC 2010 có nhãn bất thường chung. Nhóm dùng luật tách trường hợp nghi SQLi, vì vậy điểm cao trên nguồn này có thể phản ánh mức độ mô hình học lại luật. SR-BH 2020 dùng nhãn CAPEC. HttpParamsDataset cung cấp giá trị tham số được ghép vào khuôn HTTP. Hai nguồn tự sinh bổ sung văn bản bình thường khó phân loại và tình huống dò tìm. Tập ngoài của nhóm dùng SecLists và PayloadsAllTheThings, chỉ để đánh giá. [Bảng nguồn](../data/README.md) ghi điều khoản và phạm vi sử dụng.

## 2. Làm sạch và chia tập

Sau khi giới hạn mẫu theo nguồn, chương trình chuẩn hóa Host, thay User-Agent và che giá trị cookie phiên. Nó loại trùng chính xác, dùng MinHash để tìm mẫu gần trùng với ngưỡng Jaccard 0,9, sau đó gom các mẫu có cùng khuôn hoặc độ tương đồng từ 0,7 vào cùng cụm. Chia tập theo cụm với seed 42. Tỷ lệ mục tiêu là 60/20/20. Cụm lớn nhất trước khi chia chiếm 7,93%, nên tỷ lệ từng nguồn có thể lệch giữa các tập.

| Nguồn | Vào bước loại trùng | Sau loại trùng | Nhãn −1 tách riêng | Tách thêm sau chia | Nhãn 0 giữ lại | Nhãn 1 giữ lại |
|---|---:|---:|---:|---:|---:|---:|
| CSIC 2010 | 82.284 | 26.362 | 10.737 | 0 | 14.137 | 1.488 |
| SR-BH 2020 | 145.597 | 97.699 | 17.106 | 2.926 | 37.420 | 40.247 |
| HttpParams | 31.067 | 31.037 | 905 | 0 | 19.302 | 10.830 |
| hardneg | 4.640 | 4.640 | 0 | 0 | 4.640 | 0 |
| sqli_aug | 1.820 | 1.820 | 0 | 0 | 0 | 1.820 |
| **Tổng** | **265.408** | **161.558** | **28.748** | **2.926** | **75.499** | **54.385** |

Trong bước loại trùng, nhóm loại 13.210 mẫu xung đột nhãn cùng nội dung và 7.217 mẫu xung đột gần trùng. Sau chia tập, bộ lọc SR-BH tách 2.926 mẫu nhãn 0 giống SQLi, giữ lại ID, nhãn và cụm để kiểm tra. Những mẫu SR-BH nhãn nguồn 0 có tấn công khác vẫn có thể ở lớp 0 với nghĩa không phải SQLi. Phân tích chi tiết ở [#6](../docs/du-lieu/R1-SRBH-xung-dot.md).

| Tập | Tổng | Nhãn 0 | Nhãn 1 | Tỷ lệ nhãn 1 |
|---|---:|---:|---:|---:|
| Train | 78.059 | 45.425 | 32.634 | 41,81% |
| Validation | 25.893 | 15.016 | 10.877 | 42,01% |
| Test | 25.932 | 15.058 | 10.874 | 41,93% |

## 3. Rủi ro khi diễn giải điểm số

Không có cụm chung giữa ba tập chính. Trên 158.632 request gồm cả nhóm ngoài phạm vi, không có request trùng nguyên văn. Tuy vậy, train và test dùng chung 9.916 giá trị tham số chính xác và 11.319 giá trị sau chuẩn hóa. Còn 1.486 cặp giá trị gần trùng giữa hai tập. Đây là số giá trị hoặc cặp giá trị, không thể quy trực tiếp thành số request lộ nhãn. Phép kiểm bỏ qua 191.188 tham số có tên nhạy cảm và ghi nhận 14.368 tham số chứa ký tự thay thế khi giải mã.

Chỉ dựa vào nguồn, AUC trên test đạt 0,648. Dùng bộ trường metadata cũ cho AUC 0,650 và bộ đầy đủ cho 0,820. Riêng độ dài đạt 0,662. Độ dài có thể phản ánh cả nội dung thực lẫn cách tạo dữ liệu. Do vậy cần công bố điểm riêng mỗi nguồn, nhất là SR-BH, và kiểm tra tập ngoài cùng tập vàng trước khi kết luận về lưu lượng thực.

## 4. Kiểm nhãn và tập vàng

[Lượt rà #5](kiem_nhan_f09997a.md) lấy 50 mẫu CSIC nhãn −1 và hai nhóm HttpParams, mỗi nhóm 50 mẫu từ validation. Kết quả AI được ghi riêng để đối chiếu sau khi người gán hoàn tất.

Đợt #7 lấy 600 mẫu từ test với seed 20261223, chia đều ba tầng ca biên, làm rối và bình thường khó. Cả 587 cụm đều tách khỏi train và validation. Hai đợt #5 và #7 không trùng ID nhưng có một cụm chung với nhóm ngoài phạm vi. Cần giữ kín kết quả rà khi gán độc lập. [Quy trình](../docs/du-lieu/gold_set_workflow.md) yêu cầu người thứ hai gán 150 mẫu và Cohen’s kappa từ 0,8. Chỉ dùng nhãn vàng để chấm. Trước khi nộp, đối chiếu lại mã băm test với bản đóng băng.
