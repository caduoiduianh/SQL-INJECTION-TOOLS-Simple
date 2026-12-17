# Quy tắc gán nhãn (BẢN NHÁP - cần R2 và R4 xác nhận)

Trạng thái: đề xuất của R1. Chốt cùng R2 (Cường) và R4 (Duy Anh) trước khi gán tập vàng.
Sau khi đóng băng dataset v1 (01/11), sửa quy tắc = gán lại toàn bộ.

## 1. Nhãn

| Nhãn | Giá trị | Ý nghĩa |
|---|---|---|
| BENIGN | 0 | Giá trị/request người dùng bình thường |
| SQLI | 1 | Có dấu hiệu người dùng đổi **cấu trúc** truy vấn SQL |
| OTHER_ATTACK | -1 | Tấn công không phải SQLi (XSS, cmdi, path traversal...). Không vào train/val/test chính; giữ riêng `other_attack.jsonl` để phân tích báo nhầm |

Lý do không gán XSS là "bình thường": dạy mô hình sai. Không gán là "SQLi": vượt phạm vi đề tài (nhị phân SQLi, không phải anomaly detection).

## 2. Phép thử cốt lõi (dùng cho mọi ca)

> Nếu giá trị được nối nguyên văn vào truy vấn mẫu `SELECT * FROM t WHERE c = '<giá trị>'` (hoặc dạng số `c = <giá trị>`), cấu trúc truy vấn có thay đổi không?

- Có đổi cấu trúc (đóng chuỗi + toán tử / từ khóa / comment / dấu chấm phẩy) -> SQLI.
- Chỉ là dữ liệu nằm trong chuỗi -> BENIGN.

Tập vàng xác nhận thêm bằng hành vi thực thi trên DB lab (DVWA/Juice Shop) khi có thể.

## 3. Ba ca biên (đề xuất)

| Ca | Ví dụ | Nhãn đề xuất | Lý do |
|---|---|---|---|
| **Payload dò tìm** | `'`  ·  `1'`  ·  `1"`  ·  `1 or 1=1`  ·  `')` | SQLI (ghi `subtype=probe`). **Đã chốt 17/12/2026** (trưởng nhóm). CSIC: cú dò `'INJECTED_PARAM` của Paros gán `attack_family=csic_anom:sqli:probe` | Ý đồ thử đổi cấu trúc, dù chưa khai thác thành công. Dấu nháy **đứng một mình trong tên riêng** (`O'Brien`, `d'Albars`) thì BENIGN |
| **SQL sai cú pháp** | `1' UNION SELEC`  ·  `' or 1=` | SQLI nếu có >= 2 dấu hiệu độc lập (đóng chuỗi + từ khóa/toán tử/comment). Chỉ 1 dấu hiệu yếu -> xem ca dò tìm | Kẻ tấn công hay gõ dở/sqlmap bị cắt; vẫn là tấn công |
| **Text lành tính giống SQL** | `select a seat`  ·  `union station`  ·  `drop table of contents`  ·  `1 or 2 apples`  ·  `AND-1 Thailand` | BENIGN | Không đóng chuỗi, không đổi cấu trúc khi nối vào truy vấn. Đây là ca khó nhất: phải có đủ trong tập benign (hard negatives), kể cả tiếng Việt |
| **Code SQL hợp lệ do người dùng gửi** | Sinh viên hỏi bài `SELECT ho_ten FROM SinhVien WHERE ...`  ·  nộp bài tập có `UNION SELECT` hợp lệ  ·  bài viết bàn về SQLi có chuỗi `' OR '1'='1` | **Giới hạn đã biết của MVP. Đã chốt 17/12/2026** (trưởng nhóm). Không gán nhãn, không đưa vào dữ liệu học; báo cáo tách riêng (nhóm `ma_sql_hop_le`) | Nội dung giống SQLi đến từng ký tự, chỉ khác **chỗ nó được đặt vào** (ô hỏi bài hay ô đăng nhập). Mô hình chỉ đọc nội dung request nên không phân biệt được. Bộ kiểm thử 100.000 mẫu (17/12): báo nhầm 94% nhóm này |

## 3b. Ba bậc nhãn (`label_tier`)

| Bậc | Nguồn gốc | Dùng để |
|---|---|---|
| auto | nhãn của chính nguồn (CSIC normal, SR-BH CAPEC, HttpParams) | huấn luyện |
| heuristic | suy bằng regex (CSIC anomalous) | huấn luyện có điều kiện; R4 nên loại khỏi tập chấm "ML hơn luật" vì có vòng tròn |
| gold | gán tay độc lập (mục 4) | chấm điểm chính, không train |

## 4. Tập vàng (~1.000 mẫu)

- Gán thủ công, **độc lập** với ModSecurity CRS và libinjection (không được dùng chúng để hỗ trợ gán -> tránh vòng tròn nhãn).
- Hai người gán (R1 + R2). Gán chéo 200 mẫu, tính Cohen's kappa; yêu cầu >= 0,8. Dưới 0,8 -> sửa quy tắc, gán lại.
- Lấy mẫu có chủ đích: ~1/3 ca biên, ~1/3 payload làm rối (tamper), ~1/3 benign khó (nháy, từ khóa SQL, tiếng Việt).
- Nhãn `label_tier = "gold"` trong schema; tập vàng không dùng để train.

## 5. Việc cần chốt với nhóm

1. Đồng ý bảng 3 ca biên ở mục 3 chưa?
2. Header (`User-Agent`, `Host`...) có nằm trong "vùng soi" không? R1 vẫn lưu hết; R2 quyết định dùng/bỏ. **Hiện tại (17/12/2026):** dùng giá trị Cookie, bỏ các header khác; SQLi trong User-Agent là giới hạn đã biết.
3. Đơn vị gán nhãn: **mức request** (mặc định) hay mức tham số? Kế hoạch ghi chấm điểm từng tham số rồi gộp bằng max, nhưng nhãn nguồn (CSIC, SR-BH) chỉ có mức request. HttpParams là mức giá trị. Cần thống nhất để khỏi lệch giữa các nguồn.
