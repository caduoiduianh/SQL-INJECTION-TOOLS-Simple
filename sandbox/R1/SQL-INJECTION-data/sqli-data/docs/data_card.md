# Data card - SQLi HTTP request dataset (NHÁP, chưa đóng băng)

Phiên bản: v0 (chưa phải v1) · Schema: 1.0 · Người phụ trách: R1 (Chu Đức Châu Long)

## 1. Mục đích và phạm vi
Huấn luyện/đánh giá bộ phân loại nhị phân: request bình thường / có dấu hiệu SQLi.
Không dùng cho: nhận diện loại DBMS, blind/time-based SQLi theo chuỗi request, NoSQL injection, phát hiện bất thường (anomaly detection).

## 2. Nguồn

| Nguồn | Loại | Trạng thái | Ghi chú rủi ro |
|---|---|---|---|
| HttpParamsDataset | chỉ giá trị tham số (31.067) | **đã nạp** (v0) | Benign = giá trị form của CSIC 2010 (địa chỉ/tên Tây Ban Nha); SQLi = sqlmap. Hai lớp khác ngôn ngữ và phân phối ký tự -> rất dễ phân biệt. Phải cấy vào khuôn request (xem adapter) |
| CSIC 2010 | request thô, 1 ứng dụng (tienda1) | adapter xong, **chưa chạy trên dữ liệu thật** | Cũ. File normal = BENIGN (nhãn nguồn). File anomalous KHÔNG có nhãn loại: SQLi được tách bằng regex (`label_tier=heuristic`, nhiễu, có vòng tròn với đối chứng luật); phần còn lại vào `other_attack`. Probe kiểu `'` đơn lẻ có thể bị đẩy nhầm sang other_attack -> cần rà tay |
| SR-BH 2020 | request WordPress, ~907K (525K bình thường, 382K bất thường), đa nhãn CAPEC | adapter xong, **chưa chạy trên dữ liệu thật** | Nhãn gốc do ModSecurity gán rồi rà lại; còn khả năng sai. Quy tắc: cột `66 - SQL Injection`=1 -> SQLI (kể cả đồng thời nhãn khác); chỉ nhãn khác -> other_attack; Normal+tấn công cùng lúc hoặc không nhãn -> bỏ. Có dấu vân tay mạnh (Host là hostname máy tấn công, UA Nmap) -> bắt buộc scrub. Lấy mẫu có trần (reservoir, seed) để dedup chạy nổi |
| Lab: sqlmap qua proxy | tấn công sinh | chưa có (R4 dựng lab) | `--random-agent`; chuẩn hóa trường mang dấu vân tay |
| Lab: kịch bản duyệt lành tính | benign | chưa có | Cần text tiếng Việt, dấu nháy, từ khóa SQL lành tính |

## 3. Xử lý
0. **Scrub** (`scrub.py`): Host cố định, User-Agent bốc theo hash độc lập nhãn, bỏ header phụ (Accept-*, Referer, Origin, Connection...), giá trị cookie phiên -> `x`. Giữ nguyên request-target, body, Content-Type, tên cookie. Lý do: SR-BH và CSIC có dấu vân tay nguồn mà mô hình sẽ học thay cho SQLi. Hệ quả: dataset v1 KHÔNG dùng được để đánh giá khả năng của header (nếu R2 cần header thật, chạy `--no-scrub`).
1. Chuẩn hóa về schema chung (`src/sqlidata/schema.py`); query/body/cookie lưu **nguyên văn chưa giải mã**.
2. Loại trùng chính xác theo nội dung người dùng kiểm soát (bỏ qua header và cookie phiên).
3. Loại gần trùng bằng MinHash (char 5-gram, 128 hoán vị, Jaccard >= 0,9).
4. Gom cụm (cùng "xương" hoặc Jaccard >= 0,7) -> `group_id`.
5. Chia 60/20/20 theo cụm, phân tầng theo nhãn, seed 42. Test giữ phân phối tự nhiên.

## 4. Số liệu hiện có (chỉ HttpParamsDataset, v0; CSIC và SR-BH chưa có số thật)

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
- 14 mẫu ngẫu nhiên trong nhóm CSIC `other_attack` không thấy SQLi bị bỏ sót (chủ yếu sửa tham số, XSS, dò file .OLD/.Bak, session fixation). Mẫu nhỏ, cần rà thêm.
- Một giả thuyết đã kiểm tra và bác bỏ: SQLi của SR-BH có đường dẫn trông như file tĩnh thực ra là SQLi chèn vào đường dẫn (`uploads+OR+1=1/...`), không phải nhãn sai.

## 5. Giới hạn đã biết
- Rủi ro rò rỉ giữa nguồn: benign của HttpParams lấy từ giá trị form của CSIC, nên cùng một giá trị có thể nằm ở train (qua HttpParams) và test (qua CSIC); gom cụm theo request không bắt được. Cần phép kiểm tra trùng mức giá trị khi đã có số thật.
- Chưa có benign tiếng Việt, chưa có hard negatives -> chưa dùng được để báo cáo hiệu năng.
- Tập vàng chưa gán.
- SQLi trong v0 hầu hết do sqlmap sinh -> thiên lệch về cú pháp sqlmap.
- Phân bố tấn công trong dataset (~35%) KHÔNG phản ánh lưu lượng thật (tấn công << 1%); đánh giá phải mô phỏng tỉ lệ thật (việc của R4).

## 6. Băm (SHA-256)
Điền sau khi đóng băng v1 (01/11). Xem `data/processed/manifest.json`.
