# Đặc trưng nhận diện SQL Injection trong HTTP request

**Issue #8 · Cường (luogcuog) · Commit thực nghiệm `164d926`**

## Cấu hình cuối: ABC + mẫu bổ sung (25/12/2026, #9)

**Nhóm chốt XGBoost ABC Compact kèm mẫu bổ sung (quyết định #27).** Đây là AB Compact cộng thêm nhóm đặc trưng C và 12.000 mẫu học bổ sung. Huấn luyện: `python -m sqli.train train-xgb --mode ABC --tfidf compact --bo-sung`.

### Vì sao cần thêm

Trên bộ stress 100k, AB Compact chỉ bắt được khoảng 90% tấn công. Hai điểm yếu chính: SQLi trong cookie (chỉ khoảng 3% mẫu SQLi trong train nằm ở cookie) và payload dính liền giá trị, ví dụ `BKHN01and 2996=5423`.

### Nhóm C: loại từ nối 2–3

Ý tưởng của trưởng nhóm: tách request thành từng từ rồi nối các từ liền nhau để tìm dấu hiệu. Thử nhanh cho thấy nối nguyên từ gần như không giúp thêm, vì mỗi con số là một từ khác nhau. Khi đổi từ thành **loại** thì có tác dụng rõ:

| Trong request | Loại |
|---|---|
| Từ khóa SQL (`select`, `or`, `and`...) | giữ nguyên |
| Số bất kỳ | `N` |
| Chữ khác | `W` |
| Ký hiệu (`'`, `--`, `=`...) | giữ nguyên |
| Ranh giới đường dẫn, body, từng cookie | `NL` |

`BKHN01and 2996=5423` thành `W N and N = N`, cùng cấu trúc với `1 and 7=7`. Sau đó lấy TF-IDF trên cụm 2–3 loại liền nhau, tối đa 5.000 đặc trưng (`src/sqli/tokens.py`).

### Mẫu bổ sung

`src/sqli/bo_sung.py` lấy giá trị **có sẵn trong train**, cấy lại vào cookie, JSON, đường dẫn và form, 6.000 mẫu mỗi nhãn. Vị trí và tiền tố được bốc giống nhau cho cả hai nhãn. Validation, test, external và stress không đổi.

### Kết quả

Bộ stress được chia đôi theo payload gốc. Nửa "để xem" dùng khi chọn phương án, nửa "để dành" chỉ chấm một lần sau khi đã chốt. Nguồn: [thu_nhom_c_025daeb.csv](../results/thu_nhom_c_025daeb.csv), [thu_nhom_c_chot_025daeb.csv](../results/thu_nhom_c_chot_025daeb.csv).

| Phương án | Validation: recall / FPR | Nửa để xem: recall / FPR | Nửa để dành: recall / FPR |
|---|---|---|---|
| AB | 99,72% / 0,43% | 90,66% / 2,02% | 89,80% / 2,06% |
| ABC | 99,84% / 0,64% | 95,03% / 3,94% | không chấm |
| AB + bổ sung | 99,75% / 0,56% | 93,54% / 2,30% | không chấm |
| **ABC + bổ sung** | **99,84% / 0,56%** | **95,25% / 2,59%** | **95,56% / 2,27%** |

FPR trên stress không tính nhóm `ma_sql_hop_le`. Trên nửa để dành, recall trong cookie tăng từ 83,4% lên 95,9%. Đo chéo ngưỡng trên validation (5 phần × 5 seed): FPR trung bình 0,62%, cao nhất 1,63%, không lần nào vượt 2%.

### Cần nói rõ khi báo cáo

- Tiêu chí đặt trước là FPR stress tăng không quá 0,5 điểm. Trên nửa để xem, phương án được chọn tăng 0,57 điểm. Trưởng nhóm chấp nhận trước khi mở nửa để dành; trên nửa đó mức tăng là 0,21 điểm.
- Các lỗi dùng để nghĩ ra cách sửa được xem trên **cả bộ** stress trước khi chia đôi, nên nửa để dành không hoàn toàn độc lập.
- Báo nhầm tên có dấu nháy tăng từ 2,0% lên 4,4%. Mật khẩu có `';--` và câu SQL hợp lệ vẫn bị báo nhầm nhiều, vì cấu trúc giống hệt tấn công và mô hình không biết giá trị nằm ở ô nào.
- Mới chạy một seed.

## Kết quả trên dữ liệu mới (24/12/2026)

> Bảng này chọn cấu hình TF-IDF cho nhóm B. Cấu hình cuối có thêm nhóm C, xem mục trên.

Trưởng nhóm chạy lại 5 cấu hình XGBoost trên dữ liệu sau khi lọc SR-BH (`697435f3`, commit `6899d49`), **chỉ chấm validation** (25.893 mẫu). Ngưỡng chọn theo cách của #10: FPR ≤ 2% ở từng nguồn. Nguồn: [so_cau_hinh_6899d49_697435f3.csv](../results/so_cau_hinh_6899d49_697435f3.csv).

| Cấu hình | Ngưỡng | Recall | FPR | F1 | Báo nhầm | Bỏ sót | FPR đo chéo (TB / cao nhất) | Đạt |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **AB compact** | 15,25% | 99,72% | 0,43% | 99,56% | 65 | 30 | 0,44% / 1,07% | Có |
| AB base | 11,77% | 99,76% | 0,48% | 99,55% | 72 | 26 | 0,49% / 1,07% | Có |
| B compact | 27,78% | 99,50% | 0,51% | 99,40% | 77 | 54 | 0,54% / 1,37% | Có |
| AB short | 9,13% | 99,83% | 0,63% | 99,48% | 94 | 19 | 0,63% / 1,48% | Có |
| A | 85,44% | 91,25% | 0,25% | 95,25% | 38 | 952 | 0,25% / 0,47% | Không |

**AB Compact vẫn đứng đầu** theo tiêu chí của quyết định #24, nên giữ nguyên lựa chọn. Khoảng cách với AB Base rất nhỏ (7 ca báo nhầm, 4 ca bỏ sót) và chỉ chạy một seed, nên chưa thể nói Compact tốt hơn Base một cách chắc chắn. Kết luận này còn phụ thuộc cách chọn ngưỡng: với cách cũ (FPR tổng ≤ 2%) thì AB Base tốt hơn (219 báo nhầm, 14 bỏ sót, so với 293 và 15 của Compact). Nhóm dùng cách theo nguồn vì đã chốt ở #10 trước khi chạy bảng này. Compact dùng 20.000 đặc trưng thay vì 50.000 nên gọn hơn. Chỉ dùng nhóm A thì bỏ sót 952 mẫu, không đạt recall 99%.

Đo chéo: chọn ngưỡng trên 4/5 validation, đo trên 1/5 còn lại, lặp 5 seed. Môi trường: Python 3.14.10, xgboost 3.4.1, scikit-learn 1.10.0. Chạy lại: `python scripts/so_cau_hinh.py`.

> **Các phần dưới đây** là thí nghiệm ngày 21/12 trên dữ liệu **trước khi lọc SR-BH** (quyết định #26). Giữ để giải thích đặc trưng và quá trình chọn, không đưa số vào bảng cuối của báo cáo.

**Nhóm chốt XGBoost + AB Compact (quyết định #24).** Cấu hình này ghép 16 đặc trưng thủ công với TF-IDF ký tự 2–5, tối đa 20.000 đặc trưng, `min_df=2` và `sublinear_tf=True`. Trên validation, mô hình phát hiện 10.859/10.877 mẫu SQLi và báo nhầm 194/15.684 mẫu bình thường. Recall đạt 99,8345%, FPR 1,2369% và F1 99,0333%.

**Vì sao không chọn AB Short.** Theo tiêu chí ban đầu (recall cao nhất với FPR ≤ 2%) thì AB Short đứng đầu. Ngày 22/12, sau khi xem kết quả validation, nhóm đổi tiêu chí thành recall ≥ 99% và FPR ≤ 2%, rồi lấy FPR thấp nhất. Recall của cả hai đều vượt xa mục tiêu 95%, còn chỉ tiêu chưa đạt là FPR. AB Compact bỏ sót thêm 11 mẫu nhưng bớt 80 ca báo nhầm.

## AB Short, cấu hình đối chứng

AB Short dùng TF-IDF ký tự 1–3, tối đa 20.000 đặc trưng, `min_df=1`. Trên validation, mô hình phát hiện 10.870/10.877 mẫu SQLi và báo nhầm 274/15.684 mẫu bình thường. Recall đạt 99,9356%, FPR 1,7470% và F1 98,7239%.

Ngưỡng của AB Short trong lần chạy là `0.0288675669580698` trên thang 0–1 (xấp xỉ 2,8868%). Khi tái hiện kết quả, dùng giá trị gốc. Nếu huấn luyện lại, chọn lại ngưỡng trên validation. Giao diện #13 cần hỗ trợ ngưỡng dưới 5% và giữ độ chính xác của ngưỡng mô hình khi đặt lại.

- **So với B Short**, hai cấu hình cùng bỏ sót 7 mẫu. AB Short giảm 20 báo nhầm nên thắng khi xét tiêu chí phụ.
- **So với AB Base**, AB Short giảm 8 ca bỏ sót và 19 báo nhầm.
- **So với AB Compact**, AB Short phát hiện thêm 11 ca nhưng tăng 80 báo nhầm. AB Compact có FPR thấp nhất và F1 cao nhất.

## Từ request tới dữ liệu đầu vào

Với HTTP request đầy đủ, `extract_target` lấy đường dẫn và tham số, thân yêu cầu và các cặp tên–giá trị trong Cookie. Các header còn lại không đi vào bộ đặc trưng. Đầu vào dạng đoạn văn bản cũng được hỗ trợ. `prepare` giải mã URL tối đa bốn lớp, tạo bản chữ thường và hai cách xử lý chú thích nội dòng. Bản n1 thay chú thích bằng khoảng trắng, bản n2 xóa chú thích để nối phần chữ hai bên.

## Nhóm A · 16 đặc trưng thủ công

Các cờ nhận giá trị 1 khi khớp mẫu, 0 khi không khớp. Một cờ riêng lẻ không đủ để kết luận một yêu cầu là tấn công.

| Tên trong mã | Cách tính và ý nghĩa |
|---|---|
| length | Số ký tự trong phần dữ liệu đã giải mã. |
| quote_count | Tổng số dấu nháy đơn và nháy kép, kể cả dấu trong tên riêng. |
| special_count | Đếm chấm phẩy, hai dấu ngoặc tròn, dấu nhỏ hơn, lớn hơn, gạch đứng và gạch chéo ngược. |
| strong_kw | Số lần gặp từ khóa SQL đặc trưng, lấy số lớn hơn giữa n1 và n2. |
| weak_kw | Số lần gặp từ khóa cũng phổ biến trong ngôn ngữ tự nhiên, lấy số lớn hơn giữa n1 và n2. |
| tautology | Cờ khớp dạng điều kiện so sánh cùng giá trị ở hai vế trên n1 hoặc n2. |
| union_select | Cờ khớp cấu trúc kết hợp kết quả truy vấn trên n1 hoặc n2. |
| time_based | Cờ khớp cú pháp liên quan đến trì hoãn thực thi trên n1 hoặc n2. |
| stacked | Cờ khớp dấu chấm phẩy theo sau bởi từ khóa mở đầu câu lệnh trên n1 hoặc n2. |
| info_schema | Cờ khớp tên danh mục hệ thống hoặc thông tin phiên bản trên n1 hoặc n2. |
| quote_comment | Cờ phát hiện dấu nháy gần ký hiệu mở chú thích trên bản chữ thường hoặc n1. |
| comment | Cờ phát hiện ký hiệu chú thích theo mẫu quy định trong patterns.py. |
| obf_comment | Cờ phát hiện chú thích nội dòng nằm giữa các chữ cái. |
| hex | Cờ phát hiện chuỗi bắt đầu bằng 0x với ít nhất sáu chữ số thập lục phân. |
| layers | Số vòng giải mã URL thực tế đã thực hiện, từ 0 đến 4. |
| entropy | Entropy Shannon của phân bố ký tự đã giải mã, tính theo bit, bằng 0 với chuỗi rỗng. |

## Vì sao A có thể báo nhầm?

Dấu nháy trong tên O'Brien và dấu nháy trong cú pháp SQL đều làm tăng quote_count. Mật khẩu hợp lệ cũng có thể làm tăng special_count và entropy. Các biến đếm bỏ qua vị trí của ký tự. Các cờ lưu việc khớp mẫu nhưng không lưu toàn bộ văn cảnh. Đây là giả thuyết cần kiểm chứng bằng kết quả validation và phân tích các ca báo nhầm.

## Nhóm B và AB

B dùng TF-IDF trên các cụm ký tự liên tiếp sau chuẩn hóa khoảng trắng và chữ thường. Khi hai bản xử lý chú thích khác nhau, bộ chuẩn hóa ghép cả hai vào đầu vào. Cụm ký tự giữ được một phần ngữ cảnh quanh dấu câu. AB nối A và B. Với Logistic Regression, nhóm A được chuẩn hóa bằng StandardScaler.

| Mã | Khoảng n-gram | Giới hạn số đặc trưng | min_df |
|---|---|---:|---:|
| base · mặc định | 2–5 | 50 000 | 2 |
| short | 1–3 | 20 000 | 1 |
| long | 3–6 | 100 000 | 5 |
| compact · đã chốt | 2–5 | 20 000 | 2 |

Chỉ cặp base và compact cô lập thay đổi của giới hạn số đặc trưng. Hai cấu hình còn lại thay đổi đồng thời nhiều tham số, nên không thể quy toàn bộ chênh lệch cho độ dài n-gram.

## Quy trình chọn cấu hình

Chạy A một lần và B, AB mỗi nhóm bốn cấu hình cho từng mô hình Logistic Regression và XGBoost. Chỉ học từ điển và huấn luyện trên train. Chọn ngưỡng trên validation theo hàm của dự án. Loại cấu hình có FPR thực đo vượt 2%. Khi chạy thí nghiệm, bảng được xếp theo recall cao nhất, sau đó FPR thấp hơn và F1 cao hơn nếu hòa. Quyết định cuối theo tiêu chí mới nêu ở đầu file. Chỉ dùng tập test sau khi nhóm khóa cấu hình.


## Kết quả của 18 lượt chạy

Nguồn [CSV kết quả](../results/cuong_dactrung_164d926.csv). Mỗi hàng có 26.561 mẫu validation. Tất cả đạt điều kiện FPR ≤ 2% tại ngưỡng riêng. Các tỷ lệ chỉ được làm tròn khi hiển thị. LogReg là Logistic Regression.

| Mô hình | Nhóm | Cấu hình | Ngưỡng | Precision | Recall | FPR | F1 | Báo nhầm | Bỏ sót |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | AB | short | 2,8868% | 97,5413% | 99,9356% | 1,7470% | 98,7239% | 274 | 7 |
| XGBoost | B | short | 3,3632% | 97,3665% | 99,9356% | 1,8745% | 98,6344% | 294 | 7 |
| XGBoost | AB | base | 3,5760% | 97,3734% | 99,8621% | 1,8681% | 98,6020% | 293 | 15 |
| XGBoost | AB | compact | 5,9450% | 98,2448% | 99,8345% | 1,2369% | 99,0333% | 194 | 18 |
| XGBoost | B | base | 5,1015% | 97,8280% | 99,7977% | 1,5366% | 98,8031% | 241 | 22 |
| XGBoost | B | compact | 5,9721% | 97,4939% | 99,7885% | 1,7789% | 98,6279% | 279 | 23 |
| XGBoost | AB | long | 6,8981% | 97,3356% | 99,7518% | 1,8936% | 98,5289% | 297 | 27 |
| XGBoost | B | long | 9,7858% | 97,2085% | 99,5679% | 1,9829% | 98,3741% | 311 | 47 |
| LogReg | B | short | 23,3891% | 97,2210% | 99,3840% | 1,9702% | 98,2906% | 309 | 67 |
| LogReg | AB | short | 21,7737% | 97,2022% | 99,3381% | 1,9829% | 98,2585% | 311 | 72 |
| LogReg | AB | base | 23,3745% | 97,2653% | 99,0806% | 1,9319% | 98,1646% | 303 | 100 |
| LogReg | B | base | 27,1996% | 97,2824% | 99,0622% | 1,9192% | 98,1643% | 301 | 102 |
| LogReg | AB | compact | 27,4044% | 97,1834% | 98,9703% | 1,9893% | 98,0687% | 312 | 112 |
| LogReg | B | long | 32,3437% | 97,2084% | 98,9243% | 1,9702% | 98,0589% | 309 | 117 |
| LogReg | B | compact | 33,6055% | 97,2119% | 98,7313% | 1,9638% | 97,9657% | 308 | 138 |
| LogReg | AB | long | 23,3948% | 97,1853% | 98,7221% | 1,9829% | 97,9476% | 311 | 139 |
| XGBoost | A | hand | 45,1338% | 97,1002% | 95,7433% | 1,9829% | 96,4170% | 311 | 463 |
| LogReg | A | hand | 74,2944% | 96,7273% | 85,0510% | 1,9957% | 90,5142% | 313 | 1626 |

## Đóng góp của đặc trưng

Nguồn [CSV trọng số](../results/cuong_importance_164d926.csv). Bảng xếp theo độ quan trọng XGBoost trong AB Short. Hai cột LogReg là hệ số có dấu trên đặc trưng A đã chuẩn hóa. Đọc từng cột riêng vì hai thuật toán dùng thước đo khác nhau.

| Đặc trưng | XGBoost AB Short | XGBoost A | LogReg AB Short | LogReg A |
|---|---:|---:|---:|---:|
| `weak_kw` | 0,073212 | 0,482429 | 3,892716 | 4,545644 |
| `comment` | 0,060408 | 0,176592 | 1,454099 | 2,395526 |
| `strong_kw` | 0,018960 | 0,055670 | 2,435615 | 2,271077 |
| `quote_count` | 0,004246 | 0,012917 | 1,270139 | 0,593663 |
| `layers` | 0,003319 | 0,026914 | 1,053274 | 1,280811 |
| `tautology` | 0,001787 | 0,131181 | 1,223477 | 1,247207 |
| `special_count` | 0,001686 | 0,015124 | 1,360723 | 0,023693 |
| `time_based` | 0,000865 | 0,023841 | -1,087373 | -1,015484 |
| `obf_comment` | 0,000397 | 0,001881 | 0,239783 | 0,229947 |
| `length` | 0,000301 | 0,006162 | -0,403997 | 0,642757 |
| `quote_comment` | 0,000254 | 0,043594 | -0,121935 | -0,581761 |
| `entropy` | 0,000183 | 0,004332 | -0,316460 | -0,403026 |
| `union_select` | 0,000000 | 0,005412 | 0,646643 | 0,696906 |
| `stacked` | 0,000000 | 0,004513 | -0,237721 | 0,027488 |
| `info_schema` | 0,000000 | 0,000000 | 0,086301 | 0,150045 |
| `hex` | 0,000000 | 0,009438 | 0,371265 | 0,452147 |

### Vì sao A yếu hơn trên validation?

- Khi chỉ có A, XGBoost bỏ sót 463 mẫu và Logistic Regression bỏ sót 1626 mẫu. Với B Short, XGBoost chỉ bỏ sót 7 mẫu ở cùng giới hạn FPR. Kết quả này phù hợp với giả thuyết rằng ngữ cảnh ký tự giúp phân biệt các yêu cầu có số lượng dấu hoặc từ khóa tương tự.
- Với XGBoost chỉ dùng A, `weak_kw` chiếm 48,24% tổng độ quan trọng. Khi ghép B Short, hai biến thủ công đứng đầu là `weak_kw` và `comment`. Tổng độ quan trọng của 16 biến A là 16,56%. Phần còn lại ước tính 83,44% thuộc về B theo cách chuẩn hóa trọng số của XGBoost. Đây không phải tỷ lệ dự đoán đúng do mỗi nhóm tạo ra.
- Với LogReg AB Short, `weak_kw` và `strong_kw` có hệ số dương lớn nhất trong A. Các hệ số mô tả mối liên hệ khi giữ những biến khác cố định. Không thể dùng dấu hệ số hoặc độ quan trọng toàn cục để quy nguyên nhân cho một ca báo nhầm cụ thể.
- CSV chỉ lưu 15 chỉ số n-gram nổi bật của mỗi mô hình có B. Với XGBoost AB Short, ba chỉ số cao nhất là `ngram_index_9807` (0,041825), `ngram_index_13479` (0,039923), `ngram_index_11196` (0,037194). Muốn biết chuỗi tương ứng cần đúng từ điển đã học. Không so sánh trực tiếp chỉ số giữa các từ điển.

## Tái lập và giới hạn

Script `scripts/cuong_dactrung.py` không nằm trong bản phát hành, lấy tại commit [`cbd5986`](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/tree/cbd5986). Chạy script từ gốc dự án với cùng train và val, trong thư mục chưa có CSV cùng tên. Script thử cấu hình qua tham số của bộ trích xuất. Để huấn luyện bằng cấu hình đã chốt, thêm `--tfidf compact` vào lệnh `train-xgb` hoặc `compare`. Không thêm cờ này thì chương trình dùng Base.

Phiên bản Python, xgboost và scikit-learn của lần chạy: **CHƯA GHI**, chờ Cường bổ sung. Ngưỡng AB Base của lần chạy này là 0,0358, còn trên máy trưởng nhóm là 0,0348.

Các điểm số được tính lại từ TP, FP, TN, FN trong CSV để kiểm tra tính nhất quán. Việc chọn cấu hình và ngưỡng cùng trên validation có thể khiến kết quả lạc quan. Chưa kết luận về test, external hoặc stress. Chưa có dự đoán từng mẫu để kiểm tra sự khác biệt có ý nghĩa thống kê hay không.
