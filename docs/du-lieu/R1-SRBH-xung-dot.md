# R1: xung đột nhãn SR-BH và rò rỉ metadata

Ngày rà: 22/12/2026  
Nhánh: `long/r1-project-setup`  
Bộ dữ liệu: frozen `train/val/test.jsonl.xz` từ PR #33; manifest SHA-256 ghi dưới đây.

## Phạm vi và cách làm

Đọc SR-BH raw đã có trong workspace, đối chiếu hash với artifact nguồn nêu trong issue #17, rồi gọi adapter hiện hành để đếm duplicate và xung đột. Không đưa request thô vào báo cáo. Phân tích metadata fit trên train và đánh giá trên test; logistic regression dùng `newton-cg`. AUC theo nguồn chỉ tính được khi test của nguồn có cả hai lớp.

| Split | Số dòng | SHA-256 |
|---|---:|---|
| train | 79,694 | `dfbc8e499d2d2d83785fae4aa4db8dd56b6f5bef715a3af81536572b5574f077` |
| val | 26,561 | `b87679334e3fe5f731b1cd236166ed56c14c4c821fb0b64530e106a9a51c5a56` |
| test | 26,555 | `077d14d1b062187fcce8b665e2eea73b2092313c69b7a6065fa48b6aa5201f2c` |

Raw SR-BH: 907,815 dòng đọc được, 468 dòng lỗi định dạng bị bỏ qua, 432,587 exact duplicate bị bỏ qua; 2,724 content key xung đột nhãn, gồm 5,597 đại diện được giữ lại để không âm thầm chọn một nhãn. Trong các nhóm đầu được kiểm tra, mẫu thường gặp là CAPEC `000` (benign) trùng nội dung với `272` hoặc `310` (nhãn chưa biết/other); một nhóm có `000`, `126` và `242|66`, trong đó CAPEC 66 được adapter quy về SQLi. Đây là bất nhất giữa hàng nguồn/CAPEC, chưa đủ bằng chứng để kết luận request cụ thể sai nhãn.

## AUC metadata

| Bộ thuộc tính metadata | AUC test |
|---|---:|
| Tất cả nhóm | 0.8087 |
| Legacy fields | 0.6373 |
| Method | 0.5688 |
| Path | 0.6211 |
| Headers | 0.5629 |
| Request shape | 0.6675 |
| Length | 0.6495 |

Khi fit riêng trong từng nguồn, metadata-only AUC là CSIC 0.9527, HttpParams 0.9429 và SR-BH 0.6994. Hardneg và sqli_aug chỉ có một lớp trong test nên AUC không xác định. AUC nguồn-only (prior SQLi theo nguồn học từ train) là 0.6380. Bỏ từng trường khỏi bộ legacy làm AUC đổi tối đa khoảng 0.0104; bỏ `path` giảm từ 0.6373 xuống 0.6269. Kết quả cho thấy tín hiệu có ở nhiều nhóm metadata và tương quan theo nguồn, không chỉ một trường đơn lẻ.

Đây là phép đo chẩn đoán, không chứng minh metadata gây ra lỗi mô hình. Chênh lệch mạnh giữa CSIC/HttpParams và SR-BH cần được đọc cùng cách dựng từng nguồn; không dùng kết quả này một mình để sửa quy tắc scrub hoặc adapter.

## Giới hạn

Kết quả phản ánh đúng artifact frozen đã hash ở trên. Rà xung đột nêu mẫu CAPEC và tần suất, không lưu request thô. Cần kiểm tra các trường hợp đa CAPEC và đánh giá thêm bằng split theo nhóm/nguồn trước khi kết luận về khả năng tổng quát hóa. Phần này hoàn thành phân tích xung đột và metadata của task #6; việc sửa nhãn nguồn, nếu có, cần căn cứ vào rà thủ công riêng.

## Bổ sung sau khi lọc SR-BH (23/12/2026)

Chạy lại `python -m sqlidata.audit --dir data/processed` trên dữ liệu đã lọc (PR #44): train 78.059, val 25.893, test 25.932 mẫu. Không có cụm nào nằm ở hai tập.

| Bộ thuộc tính metadata | Trước lọc | Sau lọc |
|---|---:|---:|
| Tất cả nhóm | 0,8087 | 0,8197 |
| Legacy fields | 0,6373 | 0,6502 |
| Method | 0,5688 | 0,5743 |
| Path | 0,6211 | 0,6317 |
| Headers | 0,5629 | 0,5678 |
| Request shape | 0,6675 | 0,6793 |
| Length | 0,6495 | 0,6624 |
| Nguồn-only | 0,6380 | 0,6480 |
| Trong CSIC / HttpParams / SR-BH | 0,9527 / 0,9429 / 0,6994 | 0,9527 / 0,9419 / 0,7137 |

**Kết luận.** Lọc nhãn chỉ làm các chỉ số nhích khoảng 0,01. Nhóm chấp nhận mức này và ghi vào giới hạn, không sửa adapter hay `scrub.py`. Điểm trên test có thể cao hơn thực tế, vì hình dạng request của từng nguồn cũng gợi ý được nhãn. Độ dài request có thể là tín hiệu thật (payload làm request dài hơn), nên không coi toàn bộ AUC này là rò rỉ.
