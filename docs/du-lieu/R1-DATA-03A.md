# R1-DATA-03A — Near-Duplicate Review & Leakage-Safe Grouping

Ngày: 23/10/2026. Trạng thái: **hoàn thành phân tích và mô phỏng, chưa tích hợp vào build**. Không sửa raw, processed v0, nhãn, group_id hoặc split của Sample; không loại mẫu, không huấn luyện/chấm mô hình, không build v1.

## 1. Phạm vi và bằng chứng tái lập

Đã đọc R1-DATA-02.md/.json, leakage_audit.py, dedup.py và split.py. Đầu vào gồm 30.760 request HttpParams v0: train 17.927, validation 5.976, test 5.977, other_attack 880. Header chưa được chọn; query/form/JSON/cookie được dùng theo phạm vi ML. Path chỉ xuất hiện trong việc mô tả khuôn HTTP hoặc raw identity, không được dùng làm payload/đặc trưng ML hay chữ ký nối nhóm mới.

Công cụ tái dựng toàn bộ 6.298 cặp gần trùng bằng đúng cấu hình DATA-02: 15.416 giá trị đủ điều kiện, 11.535 ứng viên, char 5-gram, MinHash 128, seed 42, xác minh Jaccard thực ≥0,90. Không chạm ngân sách 2.000.000; LSH vẫn không exhaustive. Hash bốn JSONL khớp baseline DATA-02; cohort tái dựng **đúng 1.244 cặp / 795 request / 795 giá trị chuẩn hóa phân biệt**. Đối chiếu baseline toàn workspace dữ liệu: 16/16 file được theo dõi không đổi.

Các phân tích dưới đây là **review cơ học trên toàn cohort**, không phải 1.244 xác nhận thủ công hoặc thử nghiệm thực thi SQL. Nhãn nguồn/request được giữ nguyên và chỉ dùng mô tả hậu kiểm, không dùng chọn cạnh hoặc điều chỉnh quy tắc.

## 2. Phân bố cặp, nhãn và tương đồng

| Cặp split | Số cặp |
| --- | --- |
| Train–validation | 664 |
| Train–test | 335 |
| Validation–test | 245 |
| Tổng | 1244 |

Cả 1.244 cặp có hai đầu nằm trong request nhãn 1 (SQLi). Không có benign/SQLi, other/SQLi hoặc nhãn khác trong cohort này. Nhãn request không chứng minh từng tham số là SQLi.

| Jaccard tập 5-gram | Số cặp |
| --- | --- |
| 0,90–<0,95 | 635 |
| 0,95–<0,99 | 68 |
| 0,99–1,00 | 541 |

Min = 0.9000; median = 0.948096; P90 = 1.0000; max = 1.0000.

### Khác biệt phổ biến

| Chẩn đoán khác biệt | Số cặp |
| --- | --- |
| Có thay đổi dấu/ký hiệu | 1243 |
| Có thay đổi chữ | 776 |
| Có thay đổi chữ số | 12 |
| Có thay đổi khoảng trắng | 10 |
| Cùng token sau bỏ khoảng trắng/comment thường | 13 |
| Cùng dạng token sau che literal, chỉ chẩn đoán trên chuỗi audit | 3 |

Các hàng không loại trừ nhau. Chẩn đoán edit dùng SequenceMatcher trên chuỗi chuẩn hóa, không xuất nội dung. Hàng “cùng literal shape” không tự động được chấp nhận: chữ ký nối nhóm vẫn kiểm tra dạng transport-decoded giữ nguyên case/literal, trạng thái quote và ngữ cảnh dialect.

### Giới hạn quan trọng của Jaccard trên tập

**541 cặp khác chuỗi nhưng Jaccard tập bằng 1**. Trong đó **478 cặp có Jaccard multiset <0,90** khi giữ số lần xuất hiện 5-gram. Set Jaccard bỏ thông tin lặp và thứ tự: điểm 1 không có nghĩa payload giống hệt hoặc tương đương SQL.

| Jaccard multiset của 1.244 cặp | Số cặp |
| --- | --- |
| <0,50 | 84 |
| 0,50–<0,90 | 619 |
| 0,90–1,00 | 541 |

| Tỷ lệ độ dài ngắn/dài | Số cặp |
| --- | --- |
| <0,50 | 36 |
| 0,50–<0,90 | 619 |
| 0,90–1,00 | 589 |

Các số này cho thấy thay đổi tần suất/lặp và độ dài là yếu tố đáng kể. Chưa đủ để gọi các cặp là false positive: chuỗi lặp khác nhau vẫn có thể là biến thể cùng họ SQLi. Multiset chỉ được thêm để mô tả, **không dùng thay ngưỡng audit hoặc tinh chỉnh mô hình bằng test**.

### Payload và nhiều khuôn HTTP

Cả 1.244 cặp có hai đầu thuộc các khuôn HTTP khác nhau. Khuôn chỉ dùng cho thống kê: method, path, content-type, vị trí và tên tham số. Không xuất các tên/giá trị ra báo cáo. Trong 795 giá trị chuẩn hóa riêng lẻ, **0 giá trị xuất hiện ở hơn một khuôn**; vì đây là các chuỗi phân biệt, hiện tượng quan sát là **họ biến thể** trải trên nhiều khuôn, không phải cùng một payload nguyên văn bị sao chép nhiều khuôn. Cả 28 component mới gộp trong mô phỏng đều trải qua nhiều khuôn.

## 3. Phân loại bằng chứng

| Nhóm đánh giá | Kết quả | Giới hạn |
| --- | --- | --- |
| Payload giống hệt sau decode bảo thủ | 0 cặp trong cohort | Cohort DATA-02 gồm các giá trị chuẩn hóa phân biệt; không xác nhận semantic SQL equivalence |
| Biến thể cùng token do whitespace/comment thường | 13 cặp | Quan hệ lexical, không phải nhãn SQLi mới hoặc bằng chứng thực thi DB |
| Fragment/quote/dialect không đủ để parse bảo thủ | 1.039 cặp | Giữ để review, không ép chuẩn hóa |
| Khác cấu trúc token theo lexer bảo thủ | 187 cặp | Có thể cùng họ nhưng chưa đủ bằng chứng tự nối |
| Không đủ token SQL theo heuristic | 5 cặp | Không tự đổi thành benign |
| Chuỗi benign/common trong cohort | 0 cặp được phân loại common | Bộ audit đã loại common khỏi tìm kiếm gần trùng; không suy ra toàn dataset không có benign lặp |
| Trùng giả do chuẩn hóa quá mạnh | Chưa xác nhận | 0 cặp có chỉ dấu NFKC/HTML thay đổi; 0 nhóm collision dạng decode khác nhau trong toàn index, nhưng không chứng minh không có false positive |

Trong toàn dataset, 15.346 giá trị chuẩn hóa bị loại khỏi cạnh payload vì ngắn/số/tên/common. 5 hằng số phụ lặp lại trong DATA-02 nằm trong nhóm bị loại, không nối phần lớn request thành một cụm. Case literal, Unicode và HTML entity không bị tự đồng nhất trong chữ ký nối nhóm. Các thống kê đánh giá “SQLi thật” hoặc “false positive đã xác nhận” được lưu **null** trong JSON khi chưa có kiểm chứng ngữ nghĩa, thay vì gán số 0 gây hiểu nhầm.

## 4. Thiết kế grouping đề xuất

API `propose_groups()` trả về sidecar GroupingPlan, không thay đổi Sample. Index chỉ lấy các tham số ML đã chốt; không lấy path hoặc metadata làm giá trị payload. Sidecar giữ nhãn, nguồn và dialect theo từng component; không lấy đa số để đổi nhãn. Dialect được truyền tường minh qua API, không suy đoán từ payload. v0 không có trường dialect: toàn bộ 30.760 request mang metadata phụ `unknown`.

Các chính sách dưới đây là hằng số kỹ thuật khai báo trước khi xem kết quả mô phỏng; không dựa trên hiệu năng mô hình/test. Sau khi nhận diện quoting đặc thù dialect chưa được hỗ trợ, lexer được kiểm thử để chuyển các ca đó sang review, không nới ngưỡng cho đạt độ phủ.

| Quy tắc | Điều kiện | Hành động trong sidecar |
| --- | --- | --- |
| Giữ group cũ | group_id hiện có | Giữ nguyên ràng buộc cũ để không phá split/group đã có; không chạy lại dedup hoặc loại mẫu |
| R0 raw_identity | Toàn bộ chuỗi raw giống nhau | Nối nhóm bằng chứng identity; vẫn ghi nhãn/dialect xung đột |
| R1 transport_exact | Giá trị decode URL ≤3 lớp bằng nhau, giữ case/Unicode/literal; không common/frequent/lossy | Nối độc lập vị trí tham số |
| R2 whitespace_comment_tokens | Cùng token SQL bảo thủ; chỉ bỏ whitespace và comment thường ngoài quote | Nối, giữ nguyên nội dung quote, số và identifier |
| R3 literal_structure_variant | Ứng viên near đã xác minh ≥0,90 và cùng dạng token khi che số/literal; cấu trúc SQL đủ rõ | Nối họ biến thể trong mô phỏng, không tuyên bố tương đương SQL |
| Common/frequent guard | Giá trị ngắn/số/tên/common; hoặc tần suất request > max(20,ceil(1% × N)) | Không tạo cạnh payload chỉ vì các giá trị này |
| Normalization/dialect guard | Decode lỗi, literal case/NFKC/HTML chỉ giống sau audit, quote không hoàn chỉnh, executable/hint comments, backslash escapes, dollar/bracket quoting hoặc dialect khai báo không tương thích | Giữ review; không xóa cú pháp có thể mang ý nghĩa |
| Bridge/component guard | Liên thông qua nhiều cạnh, component >200 hoặc nhãn/dialect hỗn hợp | Đánh cờ cần duyệt; không tự xóa mẫu hoặc ép nhãn |

Ở N=30.760, trần tần suất là **308 request**; không có giá trị vượt trần trong tập eligible của lần chạy này. Chữ ký lexical tổng hợp cũng chịu trần này. Giá trị phổ biến nhưng có thể là SQLi sẽ bị giữ để review, không bị gọi là benign. Raw identity là ngoại lệ có bằng chứng toàn request giống nhau, không phải nối chỉ nhờ một giá trị phổ biến.

Lexer không phải SQL parser. Comment `/*!...*/` và `/*+...*/` không bị xóa; không ghép `UN/**/ION` thành UNION; không sửa whitespace bên trong literal. R1/R0 có thể giữ cùng input giữa dialect khác nhau nhưng metadata không mất; R2/R3 không nối dựa trên structural normalization khi các dialect đã khai báo khác nhau. Gold bị từ chối khỏi workflow grouping huấn luyện/mô phỏng chung.

## 5. Số lượng được xử lý theo từng quy tắc

| Xử lý trực tiếp 1.244 cặp xuyên split | Số cặp |
| --- | --- |
| R0 raw identity | 0 |
| R1 transport exact | 0 |
| R2 whitespace/comment tokens | 13 |
| R3 literal structure variant | 0 |
| Chờ review: fragment/quote/dialect | 1039 |
| Chờ review: khác cấu trúc | 187 |
| Chờ review: thiếu cấu trúc SQL | 5 |
| Tổng | 1244 |

Đây là phân loại trực tiếp loại trừ nhau. R3 có test synthetic PASS nhưng không được kích hoạt trên cohort v0 này. Không ép nối 1.231 cặp chưa đủ bằng chứng chỉ để nâng độ phủ.

| Độ phủ sau liên thông với group cũ | Số cặp |
| --- | --- |
| Nằm cùng group cũ | 0 |
| Được hỗ trợ trực tiếp bởi quy tắc mới | 13 |
| Nằm cùng component gián tiếp/bắc cầu | 19 |
| Tổng nằm cùng component đề xuất | 32 |
| Vẫn khác component | 1212 |

19 cặp nối gián tiếp **không được coi là 19 xác nhận ngữ nghĩa mới**. Grouping hạn chế leakage của 32 cặp trong sidecar, không chứng minh toàn bộ 1.244 cặp đã được xử lý. Chưa nên gọi cấu hình này leakage-free.

Khi áp dụng quy tắc trên toàn 30.760 request, bao gồm các quan hệ nội split: có **96 nhóm/cặp bằng chứng lexical**, nhiều quan hệ dư thừa hoặc đã cùng group; chỉ **39 phép union mới** làm thay đổi partition. Kết quả có **28 component gộp từ ít nhất hai group cũ**, liên quan 1527 request. Số 96, 39, 28 và 13 dùng đơn vị/phạm vi khác nhau, không cộng chúng.

## 6. So sánh grouping hiện tại và mô phỏng

| Tiêu chí | v0 đang lưu | Đề xuất bảo thủ — sidecar | Kịch bản nối mọi near — chỉ đánh đổi |
| --- | --- | --- | --- |
| Đơn vị chính | Request/skeleton theo triển khai cũ | Payload scoped + giữ group cũ | Giữ group cũ + toàn bộ 6.298 cạnh near DATA-02 |
| Số component | 19256 | 19217 | 18739 |
| Component lớn nhất | 1004 | 1004 | 1130 |
| Cặp cohort nằm cùng component | 0 | 32 | 1244 |
| Component trải nhiều main split | 0 | 22 | 51 |
| Cận dưới request phải đổi split nếu giữ mỗi component một split | 0 | 32 | 282 |
| Component có nhiều nhãn request | 3 | 3 | 3 |
| Chỉnh dataset thực tế | 0 | 0 | 0 |

Bảng v0 mô tả **group_id đang lưu**, không tái chạy `dedup_and_cluster()` hiện tại (mã đã thay đổi sau khi v0 được tạo). Đề xuất chỉ bổ sung ràng buộc payload và không phá group cũ. Kịch bản nối mọi near cố ý bỏ qua kiểm chứng cấu trúc để cho thấy cận đánh đổi; **không phải cấu hình được duyệt để tích hợp** và không tuyên bố semantic equivalence.

### Split và nhãn nếu áp dụng sau này

Với partition bảo thủ, 22 component trải nhiều split chứa tổng 1.222 request main, nhưng chỉ cần tối thiểu **32 request đổi split** theo phép mô phỏng giữ đa số của mỗi component. Phần còn lại có thể giữ split. Tie-break cố định train → val → test; đây là **cận dưới không có ràng buộc tỷ lệ 60/20/20**, không phải kết quả chạy bộ chia phân tầng.

| Chuyển split trong mô phỏng đa số | Số request |
| --- | --- |
| test->train | 11 |
| test->val | 1 |
| train->test | 11 |
| train->val | 4 |
| val->test | 1 |
| val->train | 4 |

Với kịch bản ràng buộc mọi near, cận dưới là **282 request**. Chạy một split mới theo seed/tỷ lệ/phân tầng sau này có thể đổi nhiều hơn các cận dưới này. Không có assignment mới được ghi ra JSONL. Mọi nhãn vẫn giữ nguyên: **0 nhãn đổi, 0 mẫu loại, 0 split thực tế đổi**.

### Nhãn xung đột và bắc cầu

Có **3 component nhiều nhãn**, cả 3 đã có trong group cũ; không có component nhiều nhãn mới phát sinh trong mô phỏng. Đây là cảnh báo nhãn request trong cùng group, chưa chứng minh cùng một tham số bị gán sai. Không dùng majority label để giải quyết.

Có **33 component được đánh cờ liên kết bắc cầu/chưa kiểm chứng mọi cặp**, 8 component >200 request. Các số này tính trên toàn partition, gồm ảnh hưởng group cũ, không phải 33 hoặc 8 lỗi mới. Phát hiện bắc cầu dựa trên đồ thị bằng chứng trực tiếp dạng star, không kiểm chứng toàn bộ mọi cặp nội component. Một component cùng split là ràng buộc chống leakage, **không đồng nghĩa mọi payload bên trong tương đương**. Các component này cần duyệt trước khi dùng cho build.

## 7. Unit test và toàn vẹn

| Nhóm | PASS | FAIL | SKIP |
| --- | --- | --- | --- |
| Bộ test trước DATA-03A | 91 | 0 | 0 |
| Test DATA-03A mới | 36 | 0 | 0 |
| Tổng | 127 | 0 | 0 |

Lần chạy cuối: **127 passed trong 3,97 giây**. Bao phủ cùng payload giữa query/form/JSON/cookie/header; URL encoding tối đa 3 lớp; whitespace/comment; benign/common/frequent; nhãn xung đột; Unicode/literal case; executable/dialect comments; dialect metadata; bắc cầu qua nhiều tham số; giữ group cũ; gold; độc lập thứ tự; không dùng label/split để chọn cạnh; không lộ payload; hiệu ứng set Jaccard=1 do lặp; CLI không đổi dataset/baseline và từ chối baseline không khớp.

Không có phụ thuộc mới, dùng `.venv` hiện có; `pip check` không báo lỗi. Báo cáo JSON chỉ giữ số đếm, nhãn/nguồn/dialect và tham chiếu file/dòng của 1.244 cặp cùng 28 component thay đổi. Không xuất raw, payload, tên tham số, cookie phiên hoặc token. Giá trị/chữ ký chứa nội dung chỉ tồn tại trong bộ nhớ. SHA-256: **16/16 file dữ liệu/tài liệu nguồn không đổi**, cả DATA-02 baseline cũng không bị ghi đè.

## 8. File mới và cách chạy lại

- `src/sqlidata/payload_grouping.py`: chữ ký bảo thủ, bảo vệ common/frequent/dialect, proposal không mutation, metadata/conflict/bridge và cận dưới split.

- `src/sqlidata/near_review.py`: tái dựng cohort, đối chiếu DATA-02 hashes/counts, phân tích khác biệt và hai mô phỏng, xuất sidecar an toàn ngoài dataset.

- `tests/test_payload_grouping.py`: 36 test mới.

- `docs/R1-DATA-03A.json`: kết quả máy đọc được, 1.244 tham chiếu cặp và sidecar component.

- `docs/R1-DATA-03A.md`: báo cáo này.

Không sửa schema, dedup.py, split.py, leakage_audit.py hoặc pipeline build hiện tại.

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONDONTWRITEBYTECODE = "1"
.\.venv\Scripts\python.exe -B -m sqlidata.near_review --input-dir data/processed --baseline docs/R1-DATA-02.json --output docs/R1-DATA-03A.json

$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = "1"
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests -q
```

CLI này chỉ review cohort đã audit và xác minh baseline; không thay thế CLI audit xuyên nguồn tổng quát. JSON đầu ra ghi nguyên tử ngoài thư mục input/raw/processed; không có lệnh build hoặc ghi JSONL.

## 9. Rủi ro còn lại và khuyến nghị trước ba nguồn

1. **Ưu tiên review 1.212 cặp vẫn khác component**, đặc biệt các fragment chưa parse được và 478 cặp set-score=1 nhưng multiset-score thấp. Dùng provenance nguồn/biểu thức SQL hoặc lab độc lập cùng R2/R4 để đánh giá quan hệ họ payload; không đổi nhãn dựa vào lexer này.

2. Không dùng nhãn hoặc hiệu năng test để nới quy tắc/đổi ngưỡng cho tăng độ phủ. Đóng băng policy bằng ca synthetic và train/development/dữ liệu độc lập; audit test chỉ là kiểm tra tính toàn vẹn đã cho phép.

3. Trước tích hợp CSIC/SR-BH: chuẩn hóa request/provenance ở vùng riêng, lưu vị trí và nhãn tham số khi thực sự biết, dialect có nguồn gốc, phiên bản parser/decoder và dấu vết phép chuyển đổi. Hiện toàn bộ dialect unknown; chưa có bằng chứng xuyên ba nguồn.

4. Chốt header và policy cookie phiên; xử lý request có nhãn SQLi chỉ do path ngoài phạm vi. Không tự gán nhãn tham số từ nhãn request hoặc coi các tham số phụ là payload tấn công.

5. Chạy cùng index payload trên ba nguồn trước split, duyệt xung đột nhãn và component bắc cầu/lớn. Quyết định xử lý quarantine/gold với R2/R4; không tự xóa hoặc chuyển split dữ liệu cũ.

6. Nếu duyệt tích hợp, thêm bước grouping trước split vào build ứng viên mới, giữ v0 bất biến, xuất manifest/rule version/hash/provenance, rồi chạy lại leakage audit. Grouping bảo thủ hiện tại **chưa đủ để tuyên bố sẵn sàng đóng băng v1**; kịch bản nối mọi near cũng chưa được chứng minh tránh gom nhầm.

7. LSH có thể bỏ sót ứng viên; lexer không hỗ trợ mọi DBMS/tamper, decode ba lớp và HTML/NFKC không tương đương parser ứng dụng. Không có bảo đảm loại bỏ mọi khả năng leakage.
