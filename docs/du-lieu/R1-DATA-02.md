# R1-DATA-02 — Cross-source Data Leakage Audit

Ngày kiểm tra: 23/10/2026. Trạng thái: audit chỉ đọc hoàn tất trên processed v0; **chưa đủ dữ liệu để kết luận xuyên nguồn**.

Kết luận chính: không có raw request trùng. Có 5 giá trị tham số trùng chính xác, đều khớp hằng số tham số phụ của HttpParams; có **1.244 cặp giá trị gần trùng xuyên split**, liên quan **795 request (2,58%)**, đều nằm trong ngữ cảnh request mang nhãn SQLi. Đây là tín hiệu rủi ro cần rà soát trước v1, chưa phải bằng chứng tất cả 795 request chứa tham số SQLi trùng.

## 1. Phạm vi và tổng số bản ghi

| Nguồn | Train | Validation | Test | Other attack | Tổng |
| --- | --- | --- | --- | --- | --- |
| HttpParams | 17927 | 5976 | 5977 | 880 | 30760 |
| CSIC 2010 | N/A | N/A | N/A | N/A | Chưa có trong processed |
| SR-BH 2020 | N/A | N/A | N/A | N/A | Chưa có trong processed |

Có 29.880 request trong ba tập chính và 880 other_attack được kiểm tra riêng trong cùng audit. N/A nghĩa là không có đầu vào tương ứng, không phải số 0.

Tổng cộng **77.259 lượt giá trị tham số**: query 40.046, form 15.601, JSON 15.464, cookie 6.148. Không chọn header nào vì danh sách header chưa được chốt. Path, tên tham số và metadata không được dùng làm payload so sánh. Raw chỉ được so sánh định danh toàn request và giữ tại file gốc để truy vết.

Dữ liệu raw CSIC/SR-BH vẫn có trên ổ đĩa, nhưng không được tự nạp để tạo một dataset hoặc split mới trong đợt này. Kết quả chạy ba nguồn được ghi trước đây trong Data Card không thay thế artifact đầu vào của audit hiện tại.

## 2. Phương pháp và số lượng/tỷ lệ trùng

Chuẩn hóa cố định trước khi chạy: URL decode tối đa 3 lượt → HTML entity decode một lượt → Unicode NFKC → chữ thường → bỏ khoảng trắng hai đầu. Dấu + được hiểu là khoảng trắng chỉ trong query/form, được giữ nguyên trong JSON/cookie/header. Không giải mã vô hạn, không gom khoảng trắng bên trong, không đưa path vào ML.

Gần trùng: chỉ xét giá trị chuẩn hóa dài ≥12 ký tự, loại nhóm số/tên/chuỗi chung theo quy tắc audit có sẵn; char 5-gram, MinHash 128 permutations, seed 42; LSH sinh ứng viên rồi xác minh **Jaccard thực ≥0,90** trên tập shingle. Không dùng nhãn để sinh ứng viên, chọn ngưỡng hoặc thay đổi chuẩn hóa. Nhãn chỉ được đọc sau so sánh để phân loại ngữ cảnh báo cáo.

| Mức kiểm tra | Nhóm/cặp trùng | Request liên quan | Tỷ lệ trên 30.760 | Request xuyên split | Tỷ lệ xuyên split |
| --- | --- | --- | --- | --- | --- |
| Raw chính xác | 0 | 0 | 0.00% | 0 | 0.00% |
| Giá trị nguyên văn | 5 | 25735 | 83.66% | 25735 | 83.66% |
| Giá trị chuẩn hóa | 5 | 25735 | 83.66% | 25735 | 83.66% |
| Gần trùng, khác giá trị chuẩn hóa | 6298 | 2169 | 7.05% | 795 | 2.58% |

“Nhóm” ở phép chính xác là một chữ ký xuất hiện trong ít nhất hai request khác nhau; lặp nhiều lần trong cùng request không đủ để tính. “Cặp” gần trùng là cặp **giá trị chuẩn hóa phân biệt**, không phải cặp request. Một request có thể tham gia nhiều cặp; tỷ lệ request dùng hợp của các request liên quan, không cộng số đếm giữa các hàng.

Có 30.762 giá trị nguyên văn phân biệt và 30.762 giá trị chuẩn hóa phân biệt. Không có nhóm trùng mới xuất hiện sau chuẩn hóa trong v0 này. 5 nhóm trùng liên quan 25.735 request (83,66%) là giá trị chung/ngắn; tỷ lệ này **không phải tỷ lệ leakage SQLi**. Kiểm tra đối chiếu trong bộ nhớ xác nhận cả 5 nhóm khớp tập giá trị `EXTRA_PARAMS` của adapter HttpParams; không xuất các giá trị ra báo cáo. v0 không lưu provenance từng tham số nên không thể kết luận mọi lần xuất hiện đều do khuôn chèn vào.

Gần trùng có 15,416 giá trị đủ điều kiện; kiểm tra 11,535 cặp ứng viên, xác minh 6,298 cặp. Không chạm trần 2.000.000 ứng viên. Không được diễn giải tỷ lệ khớp trong ứng viên thành tỷ lệ trên toàn bộ mọi cặp có thể có.

Phân loại cặp gần trùng: 5.314 cặp trong ngữ cảnh request SQLi, 984 cặp chưa đủ thông tin (trong other_attack); 1.244 cặp xuyên split đều ở nhóm ngữ cảnh SQLi. Không có cặp gần trùng khác nhãn request trong các cặp được phát hiện.

## 3. Ma trận overlap giữa các split

### Raw request chính xác

Đường chéo: số raw request phân biệt trong split. Ngoài đường chéo: số raw request phân biệt xuất hiện ở cả hai split.

| Split | train | val | test | other_attack |
| --- | --- | --- | --- | --- |
| train | 17927 | 0 | 0 | 0 |
| val | 0 | 5976 | 0 | 0 |
| test | 0 | 0 | 5977 | 0 |
| other_attack | 0 | 0 | 0 | 880 |

### Giá trị tham số nguyên văn / chuẩn hóa

Hai ma trận giống nhau trong lần chạy này. Đường chéo: số giá trị phân biệt trong split; ngoài đường chéo: số giá trị phân biệt chia sẻ. Các số 5 ngoài đường chéo đều là nhóm giá trị chung/ngắn đã nêu, không phải 5 SQLi payload đã xác nhận.

| Split | train | val | test | other_attack |
| --- | --- | --- | --- | --- |
| train | 17930 | 5 | 5 | 5 |
| val | 5 | 5980 | 5 | 5 |
| test | 5 | 5 | 5982 | 5 |
| other_attack | 5 | 5 | 5 | 885 |

### Gần trùng sau chuẩn hóa

Mỗi ô là số cặp giá trị gần trùng có đầu mút xuất hiện ở hai split; đường chéo là cặp xảy ra trong cùng split ở các request khác nhau. Đây không phải ma trận số request. Một cặp có thể đóng góp nhiều ô nếu giá trị xuất hiện ở nhiều split, vì vậy không cộng toàn ma trận để suy ra tổng cặp.

| Split | train | val | test | other_attack |
| --- | --- | --- | --- | --- |
| train | 2667 | 664 | 335 | 0 |
| val | 664 | 791 | 245 | 0 |
| test | 335 | 245 | 612 | 0 |
| other_attack | 0 | 0 | 0 | 984 |

Các cặp xuyên ba tập chính: train–validation 664, train–test 335, validation–test 245. Tổng 1.244 trong dữ liệu hiện tại; không có overlap gần trùng với other_attack được phát hiện.

## 4. Overlap giữa các nguồn

**Chưa thể kiểm tra HttpParams ↔ CSIC ↔ SR-BH bằng dữ liệu processed hiện có.** Công cụ hỗ trợ nhiều thư mục JSONL chuẩn schema qua nhiều tùy chọn `--input-dir`; không tự dựng thêm dữ liệu nguồn.

| Nguồn | HttpParams | CSIC | SR-BH |
| --- | --- | --- | --- |
| HttpParams | 30.762 giá trị chuẩn hóa phân biệt | N/A | N/A |
| CSIC | N/A | N/A | N/A |
| SR-BH | N/A | N/A | N/A |

Đường chéo HttpParams chỉ mô tả kích thước tập giá trị, không phải một phép kiểm tra xuyên nguồn thành công. Trong JSON, `cross_source_evaluable=false` và chỉ có nguồn thực sự hiện diện; các số đếm xuyên nguồn bằng 0 không chứng minh không có leakage khi thiếu hai nguồn còn lại.

## 5. Xung đột nhãn và trường hợp chưa đủ bằng chứng

| Mức | Quan sát | Diễn giải |
| --- | --- | --- |
| Raw giống nhau, khác nhãn | 0 nhóm | Không phát hiện trên v0 được kiểm tra |
| Giá trị nguyên văn/chuẩn hóa, khác nhãn request | 5 nhóm | Đều là giá trị chung/ngắn; chưa phải xung đột nhãn tham số |
| Cặp gần trùng, khác nhãn request | 0 cặp | Chỉ trong ứng viên LSH đã xác minh |
| Xung đột giữa các nguồn | N/A | Thiếu processed CSIC và SR-BH |

Nhãn HttpParams được chuyển sang request sau khi cấy payload; các tham số phụ vẫn dùng chung giữa benign, SQLi và other_attack. Vì vậy một giá trị có thể đi cùng nhãn 0/1/-1 mà không có lỗi gán nhãn ở cấp tham số. Công cụ ghi “label_context_conflict”, phân biệt với xung đột nhãn đã xác nhận; riêng nhóm chung/ngắn được phân loại `common_or_short_mixed_context`.

Các giá trị số, ID, tên và chuỗi ngắn không bị tự động kết luận là benign. Quy tắc common/short chỉ phục vụ triage; cả probe SQLi ngắn có thể nằm trong nhóm chưa đủ thông tin. Request SQLi không có nghĩa mọi tham số bên trong đều là SQLi. Không đổi nhãn hoặc split nào.

## 6. Mức độ nghiêm trọng và giới hạn

- **Cần ưu tiên rà soát trước v1:** 1.244 cặp gần trùng xuyên split / 795 request trong ngữ cảnh SQLi. Có khả năng cùng họ payload bị chia sang nhiều tập dù request khác khuôn, vị trí hoặc cách mã hóa. Chưa kết luận từng cặp đều có quan hệ rò rỉ ngữ nghĩa.

- **Mức thấp/chưa đủ bằng chứng:** 5 giá trị chung/ngắn trùng chính xác. Group mọi request theo các giá trị này sẽ nối phần lớn dataset thành cụm lớn và làm sai mục tiêu chia tập.

- **Chưa đánh giá được:** overlap và xung đột xuyên nguồn; header được chọn; các nguồn lab và gold.

- LSH có thể bỏ sót ứng viên; xác minh Jaccard thực chỉ loại ứng viên không đạt, không khôi phục cặp bị bỏ sót. Ngân sách không bị chạm vẫn không làm phép tìm kiếm trở thành exhaustive.

- Jaccard char 5-gram không đo tương đương ngữ nghĩa SQL, không giải rối mọi tamper; ngưỡng 0,90 có thể bỏ sót biến thể mạnh. Chuỗi ngắn/common không được xét gần trùng; URL decode bị chặn ở 3 lượt, HTML decode một lượt.

- NFKC/chữ thường/URL decoding có thể gộp chuỗi có hành vi khác nhau tùy parser/DBMS. UTF-8 decoding dùng replacement cho byte lỗi; công cụ đếm cảnh báo này. Trong v0: không có cảnh báo replacement hoặc JSON không parse được.

- `ml_parameters()` hiện giữ giá trị cuối khi JSON key/header trùng; multipart, chunked/pipelining, tên tham số và path không được kiểm tra như payload ML. Cookie phiên bị loại theo schema; tên token/authorization/password/secret được lọc thêm. Không thể bảo đảm nhận diện mọi bí mật theo tên, nên **không giá trị nào được xuất**, kể cả ngoài bộ lọc.

- Raw identity là so sánh chuỗi `raw` đang lưu trong schema bằng fingerprint nội bộ, không chứng minh dữ liệu byte trên đường truyền giống nhau trước khi nguồn được chuyển thành chuỗi.

- Báo cáo không huấn luyện, chấm điểm mô hình, chọn đặc trưng hay điều chỉnh ngưỡng dựa trên test. Các hằng số audit được khai báo trước lần chạy và giữ nguyên khi xem kết quả.

## 7. Đề xuất grouping/splitting trước v1

1. Lưu provenance từng tham số: payload gốc, tham số phụ do khuôn, nguồn/file/dòng và phép biến đổi. Không suy ngược nhãn tham số chỉ từ nhãn request.

2. Dựng chữ ký payload theo cùng phạm vi ML và chuẩn hóa đã đóng băng; so sánh xuyên vị trí query/form/JSON/cookie/header được chọn, độc lập path và tên tham số. Giữ raw để truy vết; không dùng raw làm đặc trưng.

3. Tạo cạnh ràng buộc cùng nhóm cho raw giống nhau, payload có provenance rõ hoặc các cặp gần trùng đã được xác minh/duyệt. Gom thành connected components **xuyên nguồn trước khi chia tập**. Theo dõi cụm lớn và hiệu ứng bắc cầu.

4. Không tự nối component qua mọi ID/tên/số/chuỗi ngắn chung. Chính sách loại tham số khuôn và ca ngắn phải dựa trên provenance/thiết kế, chốt trên train/development hoặc dữ liệu độc lập; không điều chỉnh bằng nhãn/hiệu năng test.

5. Đưa xung đột nhãn vào danh sách duyệt riêng; chưa đủ bằng chứng thì giữ nguyên/quarantine trong workflow được nhóm phê duyệt, không tự xóa hoặc đổi nhãn. Dữ liệu gold đi workflow độc lập.

6. Chia split theo component với seed/quy tắc cố định, kiểm tra lại overlap sau chia và lưu manifest/hash. Có thể bổ sung đánh giá giữ riêng nguồn/ứng dụng/thời gian để đo tổng quát hóa, sau khi R2/R4 chốt thiết kế.

7. Các đề xuất chỉ áp dụng cho ứng viên dataset mới được cho phép; **không chia lại hoặc sửa v0 trong đợt audit này**.

## 8. File đã tạo/sửa và cách chạy lại

Chỉ tạo 4 file; không sửa module/schema/dataset hiện có:

- `src/sqlidata/leakage_audit.py`: CLI và API audit độc lập, có chặn ghi vào raw/processed hoặc thư mục input, xuất JSON bằng thay thế file nguyên tử.

- `tests/test_leakage_audit.py`: 32 ca unit test mới trên dữ liệu tổng hợp.

- `docs/R1-DATA-02.json`: kết quả máy đọc được, cấu hình, ma trận, hash đầu vào và tham chiếu an toàn.

- `docs/R1-DATA-02.md`: báo cáo này.

Chạy từ thư mục `sqli-data/`:

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONDONTWRITEBYTECODE = "1"
.\.venv\Scripts\python.exe -B -m sqlidata.leakage_audit --input-dir data/processed --output docs/R1-DATA-02.json
```

Có thể lặp `--input-dir` cho các bộ processed chuẩn schema đã được chuẩn bị riêng. Header chỉ được thêm bằng `--selected-header` khi đã chốt; không tự thêm header trong lần chạy này. CLI không chạy `sqlidata.audit` cũ.

JSON chỉ chứa aggregate và tối đa 20 nhóm/cặp truy vết mỗi mức, mỗi nhóm tối đa 6 tham chiếu file/dòng; không chứa raw, payload, tên tham số hoặc fingerprint giá trị. Bản raw tiếp tục nằm tại đầu vào đã có; tra cứu tại máy khi được phép, không đưa bí mật vào báo cáo.

## 9. Kết quả kiểm thử và toàn vẹn

| Nhóm | PASS | FAIL | SKIP |
| --- | --- | --- | --- |
| Test trước DATA-02 | 59 | 0 | 0 |
| Unit test DATA-02 | 32 | 0 | 0 |
| Tổng | 91 | 0 | 0 |

Lần chạy cuối: 91 passed trong 3,51 giây. Bao phủ chuẩn hóa tối đa 3 lớp, HTML/NFKC, dấu + theo vị trí, raw/parameter overlap, ma trận xuyên split/nguồn, ngữ cảnh nhãn, chuỗi chung/ngắn, gần trùng xác minh Jaccard, ngân sách bị cắt, không thay đổi Sample, không lộ secret, malformed JSON, kiểm soát output và CLI kiểm tra hash.

`pip check`: không có phụ thuộc lỗi. Dùng `.venv` R1-FIX-01 và các phiên bản đã ghi trong `requirements-fix01.txt`; không cài thêm phụ thuộc. SHA-256 đối chiếu baseline: **16/16 file dữ liệu/tài liệu nguồn không đổi**, gồm cả 4 JSONL, manifest và audit cũ. CLI cũng xác nhận 4 file đầu vào không thay đổi trong lúc audit.

## 10. Điều kiện còn thiếu để build Dataset v1

- Có bộ dữ liệu chuẩn schema/provenance từ đủ HttpParams, CSIC, SR-BH để thực hiện audit xuyên nguồn thật và xử lý xung đột theo quy trình đã chốt.

- Rà soát các nhóm gần trùng SQLi-context xuyên split; thiết kế ràng buộc grouping theo payload và policy common/template trước split mới.

- Chốt danh sách header và truyền nhất quán qua scrub, dedup, trích tham số; xử lý nguồn có nhãn SQLi nhưng chỉ có dấu hiệu ở path ngoài phạm vi.

- Chốt các ca gán nhãn còn tranh luận với R2/R4, khác biệt nhãn request/nhãn tham số và chính sách cookie phiên.

- Hoàn thiện dữ liệu benign tiếng Việt/ca khó và lab; giữ gold độc lập với huấn luyện.

- Sau khi được phép build ứng viên v1 ở nơi riêng: audit lại, lưu manifest/provenance/hash, xác nhận test độc lập và chỉ đóng băng sau khi các cảnh báo được duyệt. **Chưa build Dataset v1 trong đợt này.**
