# Data card - SQLi HTTP request dataset (bản dữ liệu PR #44)

Bản sau lọc SR-BH (PR #44), **đóng băng ngày 25/12/2026** tại `2d7f368` · Schema: 1.0 · Người phụ trách: R1 (Chu Đức Châu Long)

## 1. Mục đích và phạm vi
Huấn luyện/đánh giá bộ phân loại nhị phân: request bình thường / có dấu hiệu SQLi.
Không dùng cho: nhận diện loại DBMS, blind/time-based SQLi theo chuỗi request, NoSQL injection, phát hiện bất thường (anomaly detection).

## 2. Nguồn

| Nguồn | Loại | Trạng thái | Ghi chú rủi ro |
|---|---|---|---|
| HttpParamsDataset | chỉ giá trị tham số (31.067) | Đã nạp | Benign = giá trị form của CSIC 2010 (địa chỉ/tên Tây Ban Nha); SQLi = sqlmap. Hai lớp khác ngôn ngữ và phân phối ký tự -> rất dễ phân biệt. Phải cấy vào khuôn request (xem adapter) |
| CSIC 2010 | request thô, 1 ứng dụng (tienda1) | Đã nạp và kiểm tra | Cũ. File normal = BENIGN (nhãn nguồn). File anomalous KHÔNG có nhãn loại: SQLi được tách bằng regex (`label_tier=heuristic`, nhiễu, có vòng tròn với đối chứng luật); phần còn lại vào `other_attack`. Probe kiểu `'` đơn lẻ có thể bị đẩy nhầm sang other_attack -> cần rà tay |
| SR-BH 2020 | request WordPress, ~907K (525K bình thường, 382K bất thường), đa nhãn CAPEC | Đã nạp và kiểm tra | Nhãn gốc do ModSecurity gán rồi rà lại; còn khả năng sai. Quy tắc: cột `66 - SQL Injection`=1 -> SQLI (kể cả đồng thời nhãn khác); chỉ nhãn khác -> other_attack; Normal+tấn công cùng lúc hoặc không nhãn -> bỏ. Có dấu vân tay mạnh (Host là hostname máy tấn công, UA Nmap) -> bắt buộc scrub. Lấy mẫu có trần (reservoir, seed) để dedup chạy nổi |
| hardneg | Tự sinh | 4.640 mẫu | Tên có dấu nháy, từ khóa SQL trong văn bản và tiếng Việt. Chỉ có nhãn 0 |
| sqli_aug | Tự sinh | 1.820 mẫu | Bổ sung nhóm dò tìm. Chỉ có nhãn 1 |

Giấy phép và đường dẫn tải có trong [bảng nguồn](../../data/README.md). CSIC chưa rõ điều khoản tái phân phối, nên giữ file gốc cục bộ. SR-BH dùng CC0 1.0, HttpParams dùng MIT theo bảng nguồn của dự án.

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

[Manifest](../../data/processed/manifest.json) lưu mã băm của các file JSONL sau giải nén. [Báo cáo theo nguồn](../../results/bao_cao_Long_e9de2cf.md) ghi số lượng trước và sau loại trùng, đối chiếu nhãn và giới hạn. Các mục 4a và 4b bên dưới chỉ lưu lịch sử.

## 4a. Thử nghiệm cũ chỉ dùng HttpParamsDataset (v0)

| | Số mẫu |
|---|---|
| Đầu vào | 31.067 |
| Bị loại: trùng chính xác | 0 |
| Bị loại: gần trùng (>= 0,9) | 307 |
| Xung đột nhãn | 0 |
| Còn lại | 30.760 (benign 19.304 · SQLi 10.576 · tấn công khác 880) |
| Số cụm | 19.256 (cụm lớn nhất 1.004 = 3,3%) |
| train / val / test | 17.927 / 5.976 / 5.977 (tỉ lệ SQLi ~35,4% mỗi tập) |

Kiểm tra rò rỉ (`python -m sqlidata.audit`): không cụm nào nằm ở hai tập; meta-only AUC 0,41 (khuôn không lộ nhãn);
baseline TF-IDF + LR đạt F1 0,998 -> **cờ cảnh báo**: nguồn này riêng lẻ quá dễ, kết quả không đại diện cho thực tế.

## 4b. Chạy thử đủ 3 nguồn (23/10/2026; trần benign/SQLi/other = 20.000/20.000/5.000; CHƯA đóng băng)

| Bước | Kết quả |
|---|---|
| Nạp CSIC 2010 | 72.000 benign; anomalous 24.851 = 1.880 SQLi (heuristic) + 22.971 other; bỏ 214 request vì target hỏng |
| Nạp SR-BH 2020 | 907.815 dòng; bỏ 427.354 trùng chính xác; còn duy nhất 132.779 benign / 236.025 SQLi / 111.657 other -> lấy mẫu theo trần |
| Nạp HttpParams | 31.067 |
| Dedup | vào 102.947; trùng chính xác 18.592; gần trùng 923; xung đột nhãn 2.469 (cùng nội dung) + 3.461 (gần trùng); còn 77.502 mẫu (SQLi 29.502, benign 39.044, other 8.956) |
| Cụm | 58.275 cụm, lớn nhất 1.004 (1,3%) |
| Split | train 41.130 / val 13.708 / test 13.708; SQLi 43,0% mỗi tập |

Nhận xét:
- 2.469 mẫu xung đột nhãn (cùng nội dung) đều nằm trong SR-BH: cùng một request (ví dụ cùng file ảnh, cùng trang blog) có bản gán 0, có bản gán -1 hoặc 1. Nhãn SR-BH phụ thuộc cả phần ngoài nội dung request (người gửi, phiên) mà scrub đã bỏ. Mình chưa phân tích 3.461 mẫu xung đột loại gần trùng.
- Tỉ lệ SQLi rất khác giữa các nguồn: CSIC 19%, HttpParams 35%, SR-BH 55%. source-only AUC = 0,639.
- Audit báo meta-only AUC 0,651 (cờ "khuôn lộ nhãn"). Tách theo nguồn chỉ còn 0,36 (CSIC) / 0,48 (HttpParams) / 0,54 (SR-BH) -> phần lớn là do tỉ lệ SQLi khác nhau giữa các nguồn, chưa thấy dấu vân tay header.
- Baseline TF-IDF + LR: F1 chung 0,827; theo nguồn HttpParams 0,998 (quá dễ), CSIC 0,962, SR-BH 0,732 (khó nhất, đáng tin hơn). Báo cáo hiệu năng nên tách theo nguồn.
- Cập nhật 28/12, [kiểm tay #5](kiem_tay_nhan.md) phát hiện 1 bất đồng trong 50 mẫu CSIC ngoài SQLi. Nhóm giữ nhãn nguồn cho mẫu 119 (`provincia=GuadalajaraAND 1=1`): giá trị không đóng chuỗi nên không đổi cấu trúc truy vấn.
- Lượt cũ gồm 14 mẫu ngẫu nhiên trong nhóm CSIC `other_attack` không thấy SQLi bị bỏ sót (chủ yếu sửa tham số, XSS, dò file .OLD/.Bak, session fixation). Mẫu nhỏ, cần rà thêm.
- Một giả thuyết đã kiểm tra và bác bỏ: SQLi của SR-BH có đường dẫn trông như file tĩnh thực ra là SQLi chèn vào đường dẫn (`uploads+OR+1=1/...`), không phải nhãn sai.

## 5. Giới hạn đã biết
- Rủi ro rò rỉ giữa nguồn: benign của HttpParams lấy từ giá trị form của CSIC, nên cùng một giá trị có thể nằm ở train (qua HttpParams) và test (qua CSIC); gom cụm theo request không bắt được. Cần phép kiểm tra trùng mức giá trị theo [kết quả kiểm tra tham số](../../results/leakage_f09997a.json).
- Mẫu tiếng Việt khó do nhóm tự sinh, chưa đánh giá trên lưu lượng tiếng Việt thực.
- Nhãn SQLi của SR-BH có lẫn tấn công khác. Đếm bằng biểu thức chính quy trên test, 934/7.862 mẫu nhãn 1 của nguồn này (12%) chỉ có dấu hiệu ShellShock, SSI hoặc đọc file hệ thống, thêm 689 mẫu (9%) không thấy dấu hiệu SQL. Đây là số ước lượng, chưa kiểm tay từng mẫu. Nhóm giữ nguyên dữ liệu đã đóng băng và báo thêm recall sau khi bỏ nhóm thứ nhất.
- Long đã gán 300 mẫu. Tập vàng chốt ngày 31/12/2026, 52 mẫu lệch với Duy Anh do AI phân xử.
- SQLi trong v0 hầu hết do sqlmap sinh -> thiên lệch về cú pháp sqlmap.
- Phân bố tấn công trong bản sau lọc (~42%) KHÔNG phản ánh lưu lượng thật (tấn công << 1%); đánh giá phải mô phỏng tỉ lệ thật (việc của R4).

## 6. Tập vàng #7 · 28/12/2026

Theo quyết định #28, nhóm giảm kế hoạch 600 mẫu và 150 mẫu chung xuống còn **300 và 100** vì thời gian gán hạn chế. [Mã lấy mẫu tại PR #51](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/a65cde021ed11ebcc392a397044d9adfc4b26a69/scripts/tap_vang.py) dùng seed 2026 trên test gồm 25.932 dòng, SHA-256 bắt đầu bằng `0528cda9`. Ba nhóm ca biên, dữ liệu làm rối và dữ liệu bình thường khó phân biệt có 100 mẫu mỗi nhóm. Mỗi nguồn đóng góp tối đa 50 mẫu mỗi nhóm. Cả 300 mẫu thuộc 300 cụm khác nhau.

[Phiếu của Long](../../results/tap_vang_long.csv) ở commit `7c46f19` khớp cả 300 ID theo đúng thứ tự. Phiếu có 139 SQLi, 57 tấn công khác, 71 bình thường và 33 không rõ. Giao diện ẩn nguồn, nhãn gốc và điểm mô hình. Long đã xem gợi ý AI cho mẫu 3 khi học cách dùng phiếu. Mẫu này thuộc 100 mẫu chung, cần ghi nhận ngoại lệ này khi diễn giải mức đồng thuận.

Lần so đầu ngày 28/12 trên 100 mẫu chung, hai lớp SQLi và không phải SQLi: đồng thuận 88%, **kappa 0,760**, dưới ngưỡng 0,8. Bỏ mẫu 3 thì kappa 0,777. Trước đó Duy Anh đã soát lại các dạng dễ nhầm và đổi 22 trong 300 nhãn; tính trên nhãn trước khi soát thì kappa là 0,780. Sau khi Long xem lại 33 mẫu "không rõ", kappa là **0,739**. Cả hai lần đều chưa đạt 0,8. Ngày 31/12, 52 mẫu lệch trong 300 mẫu do AI phân xử theo quy tắc, theo yêu cầu của trưởng nhóm, xem [phân xử tập vàng](../../results/tap_vang_phan_xu.md). Long chọn không rõ cho 7 mẫu. Công cụ #51 gộp mọi nhãn ngoài SQLi khi tính Kappa nhị phân và báo thêm Kappa bốn nhãn. Ngưỡng nhóm đặt cho Kappa nhị phân là 0,8. Nếu thấp hơn, nhóm rà lại quy tắc và gán lại độc lập. Khi chấm mô hình, loại các mẫu cuối cùng vẫn không rõ. Tập vàng chỉ dùng đánh giá ca khó, không dùng huấn luyện hoặc chọn ngưỡng.

Xem [quy trình hiện hành](gold_set_workflow.md) và [kết quả kiểm tra dữ liệu](../../results/xac_nhan_e9de2cf.md).
