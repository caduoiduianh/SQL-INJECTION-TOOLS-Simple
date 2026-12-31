# Dữ liệu và giới hạn của phép đánh giá

> **Bản nháp ngày 01/01/2027 · Chờ trưởng nhóm duyệt 20 mẫu.** Số liệu hiện hành lấy từ [bản 299c95e](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/tree/299c95e4200b43c0abe5f0722f72ad0eb0266126). Các đề xuất dưới đây chưa thay đổi nhãn hoặc kết quả đã công bố trong repo.

Phần của Chu Đức Châu Long trong [khung báo cáo tổng kết](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/khung_bao_cao_tong_ket.md).

## 3. Dữ liệu

Sau khi loại trùng và tách các nhóm cần kiểm tra riêng, bộ dữ liệu chính còn **129.884 yêu cầu HTTP**. Trong đó có 54.385 mẫu nhãn 1 (41,87%). Tỷ lệ này phụ thuộc vào cách thu thập và lấy mẫu của nhóm.

### 3.1. Đơn vị gán nhãn và nguồn dữ liệu

Mỗi mẫu là một HTTP request. Nhãn 1 biểu thị SQLi, nhãn 0 là lớp đối chứng và nhãn −1 dành cho tấn công khác được tách khỏi bài toán nhị phân. Người rà xét đường dẫn, tham số, nội dung thân và giá trị Cookie theo [quy tắc đã chốt](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/docs/du-lieu/quy_tac_gan_nhan.md). Nhãn 1 chỉ dấu hiệu làm thay đổi cấu trúc truy vấn, kể cả trường hợp dò tìm. Với SQL sai cú pháp, người rà tìm ít nhất hai dấu hiệu độc lập hoặc áp dụng quy tắc dò tìm. Tên riêng có dấu nháy và câu văn có từ khóa SQL vẫn có thể là nhãn 0. Mã SQL hợp lệ cần ngữ cảnh ứng dụng để phân biệt, nên nhóm báo cáo riêng.

CSIC 2010 có nhãn bất thường chung. Nhóm dùng luật tách trường hợp nghi SQLi, vì vậy điểm cao trên nguồn này có thể phản ánh mức độ mô hình học lại luật. SR-BH 2020 dùng nhãn CAPEC. HttpParamsDataset cung cấp giá trị tham số được ghép vào khuôn HTTP. Hai nguồn tự sinh bổ sung văn bản bình thường khó phân loại và tình huống dò tìm. Tập ngoài của nhóm dùng SecLists và PayloadsAllTheThings, chỉ để đánh giá. [Bảng nguồn](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/data/README.md) ghi điều khoản và phạm vi sử dụng.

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

[Biểu đồ tỷ lệ nhãn theo nguồn và số mẫu trong năm cụm lớn nhất](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/phan_bo_e9de2cf.svg)

Hai nguồn tự sinh chỉ gồm một lớp mỗi nguồn. Mô hình có thể dựa vào cách tạo yêu cầu để đoán nhãn. Cụm lớn nhất có 12.806 mẫu trong tổng số 61.118 cụm. Việc giữ cả cụm trong cùng một tập giúp ngăn các biến thể rất giống nhau xuất hiện ở cả hai phía, nhưng làm tỷ lệ chia thực tế lệch khỏi mục tiêu.

Các bảng và biểu đồ liên kết ở trên dùng [manifest](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/data/processed/manifest.json) tại `45c084c`, [audit](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/audit_f09997a.json) và [kiểm tra trùng tham số](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/leakage_f09997a.json) lưu tại `e9de2cf`. [Đối chiếu năm tệp](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/xac_nhan_e9de2cf.md) tại `8e558b4` xác nhận số dòng và mã băm.

### 3.4. Kiểm tay và tập vàng

Trong 50 mẫu CSIC mà luật xếp vào nhóm tấn công khác, người rà đánh dấu một mẫu nghi SQLi. Nhóm giữ nhãn nguồn cho mẫu 119 (`provincia=GuadalajaraAND 1=1`): giá trị không đóng chuỗi nên không đổi cấu trúc truy vấn. Hai nhóm HttpParams, mỗi nhóm 50 mẫu ở tập validation, không có bất đồng. Cận trên một phía 95% cho tỷ lệ bất đồng lần lượt là 9,14% ở CSIC và 5,82% ở mỗi nhóm HttpParams. Xem [kết quả kiểm tay](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/kiem_nhan_f09997a.md) tại `ac885bd`.

Nhóm giảm quy mô từ 600 xuống 300 mẫu và từ 150 xuống 100 mẫu gán chéo vì thời gian gán hạn chế. [Chương trình lấy mẫu](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/scripts/tap_vang.py) dùng seed 2026 trên 25.932 yêu cầu của tập test. Ba nhóm gồm 100 ca biên, 100 ca làm rối và 100 ca bình thường khó phân biệt. Mỗi cụm đóng góp tối đa một mẫu, mỗi nguồn tối đa 50 mẫu trong mỗi nhóm. Khi tái tạo, cả 300 ID khớp theo thứ tự và thuộc 300 cụm khác nhau.

**Độ đồng thuận trước phân xử.** Trên 100 mẫu chung, nhóm so sánh hai lớp SQLi và không phải SQLi. Lượt so sánh được báo cáo ngày 28/12 đạt 88% đồng thuận, κ = 0,760. Sau khi Long rà lại 33 mẫu chưa rõ, hai người cùng chọn SQLi ở 47 mẫu và cùng chọn không phải SQLi ở 40 mẫu. Có 13 bất đồng, tương ứng đồng thuận 87% và **κ = 0,739**, thấp hơn mục tiêu 0,8. Mẫu 3 có gợi ý AI khi Long làm quen công cụ. Chương trình gộp mọi nhãn ngoài SQLi vào lớp âm khi tính κ, còn khi chấm mô hình thì bỏ các mẫu cuối cùng vẫn chưa rõ.

**Nhãn dùng để chấm ngày 31/12.** Trên cả 300 mẫu, Long và Duy Anh trùng nhãn chi tiết ở 248 mẫu. Theo [PR #62](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/pull/62), AI phân xử 52 mẫu còn lại theo quy tắc nhóm. AI từng thấy nhãn nguồn của một phần dữ liệu. Bảng hướng dẫn cũng được bổ sung sau khi xem các ca lệch. Vì vậy, kết quả trên tập vàng chỉ có giá trị tham khảo. [Biên bản phân xử](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/tap_vang_phan_xu.md) ghi lý do cho từng trường hợp.

### 3.5. Tập đánh giá ngoài

Bản cũ có 300 mẫu cân bằng. Sau khi sửa bước đọc thư mục và lọc cú pháp, bản dựng tiếp theo gồm 1.775 mẫu dương tính, không có yêu cầu trùng nguyên văn với bản cũ. Bản này không đo được tỷ lệ báo nhầm vì thiếu lớp âm. Phiên bản v2 có 1.769 mẫu mỗi lớp, tổng cộng 3.538 mẫu. Vì thành phần và khuôn HTTP thay đổi, chênh lệch điểm giữa các phiên bản không thể quy riêng cho mô hình. Nguồn gồm [so sánh cũ và mới](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/external_moi_vs_cu.md) tại `b450046` và [external v2](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/external_v2.md) tại `1fa29f6`.

### 3.6. Kết quả đối chiếu với nhãn gán tay

Theo [kết quả chấm tại 6f9ad1e](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/ket_qua_cuoi_6f9ad1e.md), mô hình XGBoost ABC Compact dùng cùng ngưỡng 0,08647 trên các tập dưới đây. Tỷ lệ báo nhầm (FPR) tính trên số mẫu âm của từng tập.

| Tập | Số mẫu | Báo nhầm / mẫu âm | FPR | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Test theo nhãn nguồn | 25.932 | 162 / 15.058 | 1,08% | 99,75% | 0,9914 |
| Tập vàng theo PR #62 | 300 | 43 / 142 | 30,28% | 100% | 0,8802 |
| External v2 | 3.538 | 0 / 1.769 | 0% | 97,34% | 0,9865 |

Tập vàng có 158 mẫu SQLi, 84 mẫu bình thường và 58 mẫu tấn công khác. Mô hình nhận diện đủ 158 mẫu SQLi nhưng báo nhầm 43 mẫu âm. Trong đó, 42 trường hợp thuộc SR-BH. [Phân tích theo nguồn](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/phan_tich_ket_qua_cuoi_6f9ad1e.md) cho thấy cả 42 trường hợp này mang nhãn SQLi ở dữ liệu nguồn. Chênh lệch giữa hai FPR phản ánh cả cách chọn ca khó và khác biệt về định nghĩa nhãn. Không thể dùng mức 30,28% để dự báo trực tiếp tỷ lệ báo nhầm trên lưu lượng thực.

## 8. Giới hạn liên quan đến dữ liệu

**Độ tin cậy của nhãn.** Kappa trước phân xử chưa đạt ngưỡng nghiên cứu. Tập vàng lấy từ test và có sự tham gia của AI khi phân xử. Do đó nhóm dùng tập này để phân tích lỗi và báo cáo riêng kết quả trên test đầy đủ. Công cụ hiện chỉ đánh giá ngoại tuyến, chưa kiểm chứng khả năng vận hành trực tiếp trên luồng yêu cầu.

**Thiếu ngữ cảnh ứng dụng.** Cùng một đoạn SQL có thể là nội dung bài tập hoặc một giá trị bất thường trong biểu mẫu. Bộ phân tích chỉ xét đường dẫn, tham số, thân yêu cầu và cookie. Nội dung ở những header khác như User-Agent và Referer nằm ngoài phạm vi. Kết quả so sánh cấu hình trước khi chốt mô hình dưới đây cho thấy cần công bố riêng tỷ lệ báo nhầm với mã SQL hợp lệ.

| Cấu hình | Mã SQL hợp lệ | Nhiều ký hiệu | Tên có dấu nháy |
|---|---:|---:|---:|
| AB | 82,48% | 30,29% | 1,97% |
| ABC+bs | 86,60% | 28,75% | 4,41% |

Nguồn [thử nghiệm nhóm C](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/2d7f368/results/thu_nhom_c_chot_025daeb.csv) tại `2d7f368`. Mỗi cấu hình sử dụng ngưỡng riêng. Đây là số liệu trên các nhóm thử thách, chưa phải tỷ lệ báo nhầm của lưu lượng triển khai.

**Nhiễu nhãn SR-BH.** Nhãn SQLi của SR-BH có lẫn tấn công khác. Đếm bằng biểu thức chính quy trên test, 934/7.862 mẫu nhãn 1 của nguồn này (12%) chỉ có dấu hiệu ShellShock, SSI hoặc đọc file hệ thống, thêm 689 mẫu (9%) không thấy dấu hiệu SQL. Đây là số ước lượng, chưa kiểm tay từng mẫu. Nhóm giữ nguyên dữ liệu đã đóng băng và báo thêm recall sau khi bỏ nhóm thứ nhất.

**Khác biệt giữa các nguồn.** Sau lọc SR-BH, AUC chỉ dùng các trường metadata cũ tăng từ 0,6373 lên 0,6502 và AUC dùng đầy đủ metadata tăng từ 0,8087 lên 0,8197. Điều này cho thấy vẫn có thể phân biệt nhãn dựa trên khuôn dữ liệu. Các giá trị trước và sau lấy từ [phân tích SR-BH](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/b66b79d/docs/du-lieu/R1-SRBH-xung-dot.md) tại `b66b79d`. Mục 3.3 dùng kết quả chạy lại của Long, trong đó AUC bộ trường cũ là 0,65026.

**Mức độ đại diện.** Tập vàng được chọn có chủ đích từ chính test. Kết quả trên các ca khó chỉ bổ sung cho đánh giá theo nguồn. Mẫu tiếng Việt tự sinh và các giá trị đơn trong tập ngoài chưa phản ánh đầy đủ hành vi người dùng thực. Cần thử thêm trên lưu lượng đã ẩn danh có tỷ lệ SQLi gần môi trường dự kiến.
