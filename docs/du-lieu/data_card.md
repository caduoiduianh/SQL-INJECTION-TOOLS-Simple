# Data card · Bộ dữ liệu HTTP phát hiện SQLi

> **Bản nháp ngày 01/01/2027 · Chờ trưởng nhóm duyệt 20 mẫu.** Số liệu hiện hành lấy từ [bản 299c95e](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/tree/299c95e4200b43c0abe5f0722f72ad0eb0266126). Các đề xuất dưới đây chưa thay đổi nhãn hoặc kết quả đã công bố trong repo.

**Phụ trách dữ liệu** · Chu Đức Châu Long · Schema 1.0 · PR #44 · Đóng băng ngày 25/12/2026 tại `2d7f368`.

## 1. Mục đích và phạm vi
Huấn luyện/đánh giá bộ phân loại nhị phân: không phải SQLi / có dấu hiệu SQLi.
Không dùng cho: nhận diện loại DBMS, blind/time-based SQLi theo chuỗi request, NoSQL injection, phát hiện bất thường (anomaly detection).

## 2. Nguồn

| Nguồn | Loại | Trạng thái | Ghi chú rủi ro |
|---|---|---|---|
| HttpParamsDataset | chỉ giá trị tham số (31.067) | Đã nạp | Benign = giá trị form của CSIC 2010 (địa chỉ/tên Tây Ban Nha); SQLi = sqlmap. Hai lớp khác ngôn ngữ và phân phối ký tự -> rất dễ phân biệt. Phải cấy vào khuôn request (xem adapter) |
| CSIC 2010 | request thô, 1 ứng dụng (tienda1) | Đã nạp và kiểm tra | Cũ. File normal = BENIGN (nhãn nguồn). File anomalous KHÔNG có nhãn loại: SQLi được tách bằng regex (`label_tier=heuristic`, nhiễu, có vòng tròn với đối chứng luật); phần còn lại vào `other_attack`. Probe kiểu `'` đơn lẻ có thể bị đẩy nhầm sang other_attack → xem kết quả kiểm tay ở mục 5 |
| SR-BH 2020 | request WordPress, ~907K (525K bình thường, 382K bất thường), đa nhãn CAPEC | Đã nạp và kiểm tra | Nhãn gốc do ModSecurity gán rồi rà lại; còn khả năng sai. Quy tắc: cột `66 - SQL Injection`=1 -> SQLI (kể cả đồng thời nhãn khác); chỉ nhãn khác -> other_attack; Normal+tấn công cùng lúc hoặc không nhãn -> bỏ. Có dấu vân tay mạnh (Host là hostname máy tấn công, UA Nmap) -> bắt buộc scrub. Lấy mẫu có trần (reservoir, seed) để dedup chạy nổi |
| hardneg | Tự sinh | 4.640 mẫu | Tên có dấu nháy, từ khóa SQL trong văn bản và tiếng Việt. Chỉ có nhãn 0 |
| sqli_aug | Tự sinh | 1.820 mẫu | Bổ sung nhóm dò tìm. Chỉ có nhãn 1 |

Giấy phép và đường dẫn tải có trong [bảng nguồn](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/data/README.md). CSIC chưa rõ điều khoản tái phân phối, nên giữ file gốc cục bộ. SR-BH dùng CC0 1.0, HttpParams dùng MIT theo bảng nguồn của dự án.

## 3. Xử lý
0. **Scrub** (`scrub.py`): Host cố định, User-Agent bốc theo hash độc lập nhãn, bỏ header phụ (Accept-*, Referer, Origin, Connection...), giá trị cookie phiên -> `x`. Giữ nguyên request-target, body, Content-Type, tên cookie. Lý do: SR-BH và CSIC có dấu vân tay nguồn mà mô hình sẽ học thay cho SQLi. Hệ quả: dataset v1 KHÔNG dùng được để đánh giá khả năng của header (nếu R2 cần header thật, chạy `--no-scrub`).
1. Chuẩn hóa về schema chung (`src/sqlidata/schema.py`); query/body/cookie lưu **nguyên văn chưa giải mã**.
2. Loại trùng chính xác theo nội dung người dùng kiểm soát (bỏ qua header và cookie phiên).
3. Loại gần trùng bằng MinHash (char 5-gram, 128 hoán vị, Jaccard >= 0,9).
4. Gom cụm (cùng "xương" hoặc Jaccard >= 0,7) -> `group_id`.
5. Chia 60/20/20 theo cụm, phân tầng theo nhãn, seed 42. Tỷ lệ nhãn phản ánh cách lấy mẫu của nhóm.
6. Sau khi chia, `--loc-srbh` tách 2.926 mẫu SR-BH nhãn 0 giống SQLi. Giữ nguyên nhãn và cụm. Không đưa nhóm này vào học hay chấm.

## 4. Bản dùng chung sau lọc (PR #44)

| Tập | Nhãn 0 | Nhãn 1 | Tổng |
|---|---:|---:|---:|
| Train | 45.425 | 32.634 | 78.059 |
| Validation | 15.016 | 10.877 | 25.893 |
| Test | 15.058 | 10.874 | 25.932 |

[Manifest](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/data/processed/manifest.json) lưu mã băm của các file JSONL sau giải nén. [Báo cáo theo nguồn](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/bao_cao_Long_e9de2cf.md) ghi số lượng trước và sau loại trùng, đối chiếu nhãn và giới hạn. Các thử nghiệm trước khi đóng băng được lưu trong [data card gốc](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/docs/du-lieu/data_card.md).

Bộ chính có 129.884 yêu cầu, gồm 75.499 nhãn 0 và 54.385 nhãn 1. Tập test đã đối chiếu SHA-256 sau giải nén với manifest, giá trị `0528cda9ec17877f01c71b4f73d1c5e47e0cd6b5b1fbaa38901053bbb48e835c`.

## 5. Kiểm tra chất lượng và giới hạn

- [Kiểm tay #5](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/kiem_nhan_f09997a.md) ghi nhận 1 bất đồng trong 50 mẫu CSIC ngoài SQLi. Nhóm giữ nhãn nguồn sau khi xét ngữ cảnh. Hai nhóm HttpParams trên validation, mỗi nhóm 50 mẫu, đều không có bất đồng. Các lượt cũ được báo cáo riêng.
- [Phân tích #6](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/docs/du-lieu/R1-SRBH-xung-dot.md) ghi nhận không trùng cụm giữa các tập. AUC chỉ dùng nguồn là 0,648, dùng metadata cũ là 0,650 và đầy đủ là 0,820. [Kiểm tra tham số](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/leakage_f09997a.json) cho thấy giá trị vẫn có thể lặp giữa train và test.
- Nhãn nguồn SR-BH có thể bao gồm tấn công khác. Nhãn 0 của bộ chính có nghĩa không phải SQLi theo phạm vi phân loại. Tỷ lệ SQLi 41,87% phụ thuộc cách lấy mẫu. Dữ liệu tiếng Việt tự sinh và tập ngoài dùng khuôn cố định hạn chế khả năng suy rộng.
- Chỉ dùng tập vàng để đánh giá bổ sung. Tập này nằm trong test, không được cộng thêm vào tổng số yêu cầu, dùng huấn luyện hoặc chọn ngưỡng.

## 6. Tập vàng và lịch sử nhãn

Nhóm giảm quy mô từ 600 xuống 300 mẫu và từ 150 xuống 100 mẫu gán chéo vì thời gian gán hạn chế. [Chương trình lấy mẫu](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/scripts/tap_vang.py) dùng seed 2026 trên 25.932 yêu cầu của tập test. Ba nhóm gồm 100 ca biên, 100 ca làm rối và 100 ca bình thường khó phân biệt. Mỗi cụm đóng góp tối đa một mẫu, mỗi nguồn tối đa 50 mẫu trong mỗi nhóm. Khi tái tạo, cả 300 ID khớp theo thứ tự và thuộc 300 cụm khác nhau.

**Độ đồng thuận trước phân xử.** Trên 100 mẫu chung, nhóm so sánh hai lớp SQLi và không phải SQLi. Lượt so sánh được báo cáo ngày 28/12 đạt 88% đồng thuận, κ = 0,760. Sau khi Long rà lại 33 mẫu chưa rõ, hai người cùng chọn SQLi ở 47 mẫu và cùng chọn không phải SQLi ở 40 mẫu. Có 13 bất đồng, tương ứng đồng thuận 87% và **κ = 0,739**, thấp hơn mục tiêu 0,8. Mẫu 3 có gợi ý AI khi Long làm quen công cụ. Chương trình gộp mọi nhãn ngoài SQLi vào lớp âm khi tính κ, còn khi chấm mô hình thì bỏ các mẫu cuối cùng vẫn chưa rõ.

**Nhãn dùng để chấm ngày 31/12.** Trên cả 300 mẫu, Long và Duy Anh trùng nhãn chi tiết ở 248 mẫu. Theo [PR #62](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/pull/62), AI phân xử 52 mẫu còn lại theo quy tắc nhóm. AI từng thấy nhãn nguồn của một phần dữ liệu. Bảng hướng dẫn cũng được bổ sung sau khi xem các ca lệch. Vì vậy, kết quả trên tập vàng chỉ có giá trị tham khảo. [Biên bản phân xử](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/tap_vang_phan_xu.md) ghi lý do cho từng trường hợp.

| Phiếu Long | SQLi | Bình thường | Tấn công khác | Chưa rõ |
|---|---:|---:|---:|---:|
| [Trước rà soát, 7c46f19](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/7c46f19/results/tap_vang_long.csv) | 139 | 71 | 57 | 33 |
| [Sau PR #60](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/tap_vang_long.csv) | 159 | 80 | 61 | 0 |

### Rà soát bổ sung ngày 01/01/2027 — chờ duyệt

Long rà lại 52 mẫu bất đồng trong phiếu `long_52_gan_lai.csv`. Trong đó, 32 nhãn khớp PR #62, 18 mẫu chưa rõ và 2 mẫu có nhãn xác định khác bản đã chốt. Người gán độc lập nhận đúng 20 mẫu sau cùng, với thứ tự xáo trộn và nhãn cũ được ẩn. Phiếu `gan_doc_lap_20.csv` có 20 ID duy nhất và đủ ghi chú.

| STT gốc | Long rà lại | Người gán độc lập | Cách diễn giải |
|---|---|---|---|
| 18 mẫu còn lại | Chưa rõ | Chưa rõ | Cần áp dụng quy tắc từng trường hợp |
| 114 | Tấn công khác | Chưa rõ | Chưa thống nhất |
| 281 | Tấn công khác | Tấn công khác | Cùng đề xuất thay nhãn của PR #62 |

Hai phiếu trùng 19/20 lựa chọn, nhưng chỉ mẫu 281 có cùng nhãn xác định. Nhóm chọn 20 mẫu vì còn vướng mắc, trong đó chỉ 6 mẫu thuộc bộ 100 mẫu chung. Theo [quy trình gán nhãn](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/docs/du-lieu/gold_set_workflow.md), giữ nguyên κ trước thảo luận. Lượt rà này chưa chứng minh đạt ngưỡng 0,8.

**Đề xuất để duyệt.** Bảng phân xử do AI hỗ trợ tổng hợp đề nghị giữ 19 nhãn và chuyển mẫu 281 từ bình thường sang tấn công khác. Sau hai lần giải mã, 281 có ký tự xuống dòng trước dấu hiệu thiết lập cookie, còn 114 không có. Cần xác nhận cách áp dụng mục 6 cho hai trường hợp này, quy tắc dấu nháy đơn lẻ ở 223 và nhiễu máy quét ở 239.

| Phiên bản | SQLi | Bình thường | Tấn công khác | Tổng |
|---|---:|---:|---:|---:|
| [PR #62, đang dùng](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/299c95e4200b43c0abe5f0722f72ad0eb0266126/results/tap_vang_chot.csv) | 158 | 84 | 58 | 300 |
| Nếu duyệt nguyên đề xuất | 158 | 83 | 59 | 300 |

Riêng thay đổi ở 281 giữ nguyên lớp âm nên không làm thay đổi chỉ số nhị phân. Nếu quyết định cuối làm thay đổi lớp nhị phân hoặc để lại mẫu chưa rõ, cần ghi số mẫu loại, số mẫu thực chấm và tính lại chỉ số trên cùng mô hình, cùng ngưỡng. Không dùng kết quả này để chọn lại ngưỡng.
