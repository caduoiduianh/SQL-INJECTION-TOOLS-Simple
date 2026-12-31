# Dữ liệu và giới hạn của phép đánh giá

Bản nháp của Long cho [báo cáo tổng kết](khung_bao_cao_tong_ket.md) · 28/12/2026

## 3. Dữ liệu

Sau khi loại trùng và tách các nhóm cần kiểm tra riêng, bộ dữ liệu chính còn **129.884 yêu cầu HTTP**. Trong đó có 54.385 mẫu nhãn 1 (41,87%). Tỷ lệ này phụ thuộc vào cách thu thập và lấy mẫu của nhóm.

### 3.1. Đơn vị gán nhãn và nguồn dữ liệu

Mỗi mẫu là một HTTP request. Nhãn 1 biểu thị SQLi, nhãn 0 là lớp đối chứng và nhãn −1 dành cho tấn công khác được tách khỏi bài toán nhị phân. Người rà xét đường dẫn, tham số, nội dung thân và giá trị Cookie theo [quy tắc đã chốt](../docs/du-lieu/quy_tac_gan_nhan.md). Nhãn 1 chỉ dấu hiệu làm thay đổi cấu trúc truy vấn, kể cả trường hợp dò tìm. Với SQL sai cú pháp, người rà tìm ít nhất hai dấu hiệu độc lập hoặc áp dụng quy tắc dò tìm. Tên riêng có dấu nháy và câu văn có từ khóa SQL vẫn có thể là nhãn 0. Mã SQL hợp lệ cần ngữ cảnh ứng dụng để phân biệt, nên nhóm báo cáo riêng.

CSIC 2010 có nhãn bất thường chung. Nhóm dùng luật tách trường hợp nghi SQLi, vì vậy điểm cao trên nguồn này có thể phản ánh mức độ mô hình học lại luật. SR-BH 2020 dùng nhãn CAPEC. HttpParamsDataset cung cấp giá trị tham số được ghép vào khuôn HTTP. Hai nguồn tự sinh bổ sung văn bản bình thường khó phân loại và tình huống dò tìm. Tập ngoài của nhóm dùng SecLists và PayloadsAllTheThings, chỉ để đánh giá. [Bảng nguồn](../data/README.md) ghi điều khoản và phạm vi sử dụng.

### 3.2. Làm sạch và chia tập

Sau khi giới hạn mẫu theo nguồn, chương trình chuẩn hóa Host, thay User-Agent và che giá trị cookie phiên. Nó loại trùng chính xác, dùng MinHash để tìm mẫu gần trùng với ngưỡng Jaccard 0,9, sau đó gom các mẫu có cùng khuôn hoặc độ tương đồng từ 0,7 vào cùng cụm. Chia tập theo cụm với seed 42. Tỷ lệ mục tiêu là 60/20/20. Cụm lớn nhất trước khi chia chiếm 7,93%, nên tỷ lệ từng nguồn có thể lệch giữa các tập.

| Nguồn | Vào bước loại trùng | Sau loại trùng | Nhãn −1 tách riêng | Tách thêm sau chia | Nhãn 0 giữ lại | Nhãn 1 giữ lại |
|---|---:|---:|---:|---:|---:|---:|
| CSIC 2010 | 82.284 | 26.362 | 10.737 | 0 | 14.137 | 1.488 |
| SR-BH 2020 | 145.597 | 97.699 | 17.106 | 2.926 | 37.420 | 40.247 |
| HttpParams | 31.067 | 31.037 | 905 | 0 | 19.302 | 10.830 |
| hardneg | 4.640 | 4.640 | 0 | 0 | 4.640 | 0 |
| sqli_aug | 1.820 | 1.820 | 0 | 0 | 0 | 1.820 |
| **Tổng** | **265.408** | **161.558** | **28.748** | **2.926** | **75.499** | **54.385** |

Trong bước loại trùng, nhóm loại 13.210 mẫu xung đột nhãn cùng nội dung và 7.217 mẫu xung đột gần trùng. Sau chia tập, bộ lọc SR-BH tách 2.926 mẫu nhãn 0 giống SQLi, giữ lại ID, nhãn và cụm để kiểm tra. Những mẫu SR-BH nhãn nguồn 0 có tấn công khác vẫn có thể ở lớp 0 với nghĩa không phải SQLi. Phân tích chi tiết ở [#6](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/b66b79d/docs/du-lieu/R1-SRBH-xung-dot.md).

| Tập | Tổng | Nhãn 0 | Nhãn 1 | Tỷ lệ nhãn 1 |
|---|---:|---:|---:|---:|
| Train | 78.059 | 45.425 | 32.634 | 41,81% |
| Validation | 25.893 | 15.016 | 10.877 | 42,01% |
| Test | 25.932 | 15.058 | 10.874 | 41,93% |

### 3.3. Rủi ro khi diễn giải điểm số

Không có cụm chung giữa ba tập chính. Trên 158.632 request gồm cả nhóm ngoài phạm vi, không có request trùng nguyên văn. Tuy vậy, train và test dùng chung 9.916 giá trị tham số chính xác và 11.319 giá trị sau chuẩn hóa. Còn 1.486 cặp giá trị gần trùng giữa hai tập. Đây là số giá trị hoặc cặp giá trị, không thể quy trực tiếp thành số request lộ nhãn. Phép kiểm bỏ qua 191.188 tham số có tên nhạy cảm và ghi nhận 14.368 tham số chứa ký tự thay thế khi giải mã.

Chỉ dựa vào nguồn, AUC trên test đạt 0,648. Dùng bộ trường metadata cũ cho AUC 0,650 và bộ đầy đủ cho 0,820. Riêng độ dài đạt 0,662. Độ dài có thể phản ánh cả nội dung thực lẫn cách tạo dữ liệu. Do vậy cần công bố điểm riêng mỗi nguồn, nhất là SR-BH, và kiểm tra tập ngoài cùng tập vàng trước khi kết luận về lưu lượng thực.

![Tỷ lệ nhãn theo nguồn và số mẫu trong năm cụm lớn nhất](phan_bo_e9de2cf.svg)

Hai nguồn tự sinh chỉ gồm một lớp mỗi nguồn. Mô hình có thể dựa vào cách tạo yêu cầu để đoán nhãn. Cụm lớn nhất có 12.806 mẫu trong tổng số 61.118 cụm. Việc giữ cả cụm trong cùng một tập giúp ngăn các biến thể rất giống nhau xuất hiện ở cả hai phía, nhưng làm tỷ lệ chia thực tế lệch khỏi mục tiêu.

Các bảng và hình trên dùng [manifest](../data/processed/manifest.json) tại `45c084c`, [audit](audit_f09997a.json) và [kiểm tra trùng tham số](leakage_f09997a.json) lưu tại `e9de2cf`. [Đối chiếu năm tệp](xac_nhan_e9de2cf.md) tại `8e558b4` xác nhận số dòng và mã băm.

### 3.4. Kiểm tay và tập vàng

Trong 50 mẫu CSIC mà luật xếp vào nhóm tấn công khác, người rà đánh dấu một mẫu nghi SQLi. Nhóm giữ nhãn nguồn cho mẫu 119 (`provincia=GuadalajaraAND 1=1`): giá trị không đóng chuỗi nên không đổi cấu trúc truy vấn. Hai nhóm HttpParams, mỗi nhóm 50 mẫu ở tập validation, không có bất đồng. Cận trên một phía 95% cho tỷ lệ bất đồng lần lượt là 9,14% ở CSIC và 5,82% ở mỗi nhóm HttpParams. Xem [kết quả kiểm tay](kiem_nhan_f09997a.md) tại `ac885bd`.

Do thời gian gán hạn chế, nhóm giảm kế hoạch từ 600 mẫu với 150 mẫu chung xuống 300 mẫu với 100 mẫu chung. Nhóm dùng seed 2026 để chọn từ test 100 ca biên, 100 ca làm rối và 100 ca bình thường khó phân biệt, mỗi cụm tối đa một mẫu. Giao diện ẩn nhãn nguồn và dự đoán. [Phiếu Long](tap_vang_long.csv) tại `7c46f19` có 139 SQLi, 57 tấn công khác, 71 bình thường và 33 chưa rõ. Đây là kết quả của một người gán.

Mẫu số 3 có gợi ý AI khi làm quen công cụ. Lần so đầu ngày 28/12 trên 100 mẫu chung, hai lớp SQLi và không phải SQLi: đồng thuận 88%, **kappa 0,760**, dưới ngưỡng 0,8. Bỏ mẫu 3 thì kappa 0,777. Trước đó Duy Anh đã soát lại các dạng dễ nhầm và đổi 22 trong 300 nhãn; tính trên nhãn trước khi soát thì kappa là 0,780. Sau khi Long xem lại 33 mẫu "không rõ", kappa là **0,739**. Cả hai lần đều chưa đạt 0,8. Ngày 31/12, 52 mẫu lệch trong 300 mẫu do AI phân xử theo quy tắc, theo yêu cầu của trưởng nhóm, xem [phân xử tập vàng](tap_vang_phan_xu.md). Nhóm đặt ngưỡng 0,8 cho Kappa nhị phân và loại các mẫu còn chưa rõ sau phân xử khi chấm mô hình. Xem [quy trình và giới hạn](../docs/du-lieu/data_card.md) tại `8e558b4`.

### 3.5. Tập đánh giá ngoài

Bản cũ có 300 mẫu cân bằng. Sau khi sửa bước đọc thư mục và lọc cú pháp, bản dựng tiếp theo gồm 1.775 mẫu dương tính, không có yêu cầu trùng nguyên văn với bản cũ. Bản này không đo được tỷ lệ báo nhầm vì thiếu lớp âm. Phiên bản v2 có 1.769 mẫu mỗi lớp, tổng cộng 3.538 mẫu. Vì thành phần và khuôn HTTP thay đổi, chênh lệch điểm giữa các phiên bản không thể quy riêng cho mô hình. Nguồn gồm [so sánh cũ và mới](external_moi_vs_cu.md) tại `b450046` và [external v2](external_v2.md) tại `1fa29f6`.

## 8. Giới hạn liên quan đến dữ liệu

**Thiếu ngữ cảnh ứng dụng.** Cùng một đoạn SQL có thể là nội dung bài tập hoặc một giá trị bất thường trong biểu mẫu. Bộ phân tích chỉ xét đường dẫn, tham số, thân yêu cầu và cookie. Nội dung ở những header khác như User-Agent và Referer nằm ngoài phạm vi. Kết quả thử nghiệm theo nhóm dưới đây cho thấy cần công bố riêng tỷ lệ báo nhầm với mã SQL hợp lệ.

| Cấu hình | Mã SQL hợp lệ | Nhiều ký hiệu | Tên có dấu nháy |
|---|---:|---:|---:|
| AB | 82,48% | 30,29% | 1,97% |
| ABC+bs | 86,60% | 28,75% | 4,41% |

Nguồn [thử nghiệm nhóm C](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/2d7f368/results/thu_nhom_c_chot_025daeb.csv) tại `2d7f368`. Mỗi cấu hình sử dụng ngưỡng riêng. Đây là số liệu trên các nhóm thử thách, chưa phải tỷ lệ báo nhầm của lưu lượng triển khai.

**Nhiễu nhãn SR-BH.** Nhãn SQLi của SR-BH có lẫn tấn công khác. Đếm bằng biểu thức chính quy trên test, 934/7.862 mẫu nhãn 1 của nguồn này (12%) chỉ có dấu hiệu ShellShock, SSI hoặc đọc file hệ thống, thêm 689 mẫu (9%) không thấy dấu hiệu SQL. Đây là số ước lượng, chưa kiểm tay từng mẫu. Nhóm giữ nguyên dữ liệu đã đóng băng và báo thêm recall sau khi bỏ nhóm thứ nhất.

**Khác biệt giữa các nguồn.** Sau lọc SR-BH, AUC chỉ dùng các trường metadata cũ tăng từ 0,6373 lên 0,6502 và AUC dùng đầy đủ metadata tăng từ 0,8087 lên 0,8197. Điều này cho thấy vẫn có thể phân biệt nhãn dựa trên khuôn dữ liệu. Các giá trị trước và sau lấy từ [phân tích SR-BH](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/b66b79d/docs/du-lieu/R1-SRBH-xung-dot.md) tại `b66b79d`. Mục 3.3 dùng kết quả chạy lại của Long, trong đó AUC bộ trường cũ là 0,65026.

**Mức độ đại diện.** Tập vàng được chọn có chủ đích từ chính test. Kết quả trên các ca khó chỉ bổ sung cho đánh giá theo nguồn. Mẫu tiếng Việt tự sinh và các giá trị đơn trong tập ngoài chưa phản ánh đầy đủ hành vi người dùng thực. Cần thử thêm trên lưu lượng đã ẩn danh có tỷ lệ SQLi gần môi trường dự kiến.
