# PROJECT LOG — Phát hiện SQL Injection trong HTTP request bằng ML

> File này ghi lại quá trình thực hiện dự án, từ lúc lên kế hoạch đến khi hoàn thành.
> Quy tắc: không xóa lịch sử. Thay đổi quan trọng ghi vào mục 6 (Quyết định) hoặc mục 7 (Vấn đề), kèm ngày.
> Ký hiệu: **[ĐỀ XUẤT]** = Claude đề xuất, chờ người dùng xác nhận. **[ĐÃ CHỐT]** = người dùng đã đồng ý.

---

## 1. Thông tin dự án

| Mục | Nội dung |
|---|---|
| Tên dự án | Nghiên cứu và xây dựng công cụ phát hiện SQL Injection trong HTTP request bằng ML |
| Ngày bắt đầu | 15/12/2026 |
| Trạng thái | Đã chốt kế hoạch MVP, sẵn sàng bắt đầu giai đoạn 1 |
| Giai đoạn hiện tại | 1. Dữ liệu và đặc trưng (giai đoạn 0 đã xong ngày 15/12/2026) |

## 2. Bài toán và mục tiêu

### Mục tiêu nghiên cứu
Đạt được các kết quả sau:

- **a)** Xác định và trích xuất được các đặc trưng của HTTP request có liên quan đến tấn công SQL Injection.
- **b)** Xây dựng được mô hình Machine Learning có khả năng phân loại HTTP request thành bình thường và có dấu hiệu SQL Injection.
- **c)** Thực nghiệm, so sánh và đánh giá một số thuật toán ML để lựa chọn mô hình phù hợp.
- **d)** Xây dựng được công cụ thử nghiệm phát hiện và cảnh báo SQL Injection từ HTTP request.

### Dự kiến sản phẩm, kết quả

- **a)** Mô hình ML phát hiện SQL Injection, kèm kết quả thực nghiệm và so sánh các thuật toán.
- **b)** Công cụ demo cho phép nhập/thu nhận HTTP request và cảnh báo request có khả năng chứa SQL Injection.

### Phạm vi MVP

**Bản MVP bắt buộc đủ tất cả mục tiêu a–d và sản phẩm a–b ở trên.** Bảng đối chiếu:

| Yêu cầu | Nội dung | Giai đoạn đáp ứng | Tiêu chí hoàn thành (MVP) | Trạng thái |
|---|---|---|---|---|
| Mục tiêu a | Xác định và trích xuất đặc trưng HTTP request liên quan SQLi | 1 | Có danh sách đặc trưng và code trích xuất chạy được trên request | Chưa làm |
| Mục tiêu b | Mô hình ML phân loại bình thường / có dấu hiệu SQLi | 2 | Có mô hình đã train, dự đoán được nhãn cho request mới | Chưa làm |
| Mục tiêu c | Thực nghiệm, so sánh, đánh giá một số thuật toán, chọn mô hình | 2 | Có bảng so sánh ít nhất 4 thuật toán trên cùng tập test, nêu rõ mô hình được chọn và lý do | Chưa làm |
| Mục tiêu d | Công cụ thử nghiệm phát hiện và cảnh báo | 3 | Giao diện web chạy được từ đầu đến cuối: người dùng dán/nhập/tải lên request, nhận kết quả và cảnh báo | Chưa làm |
| Sản phẩm a | Mô hình ML + kết quả thực nghiệm + so sánh thuật toán | 2, 4 | Có mô hình lưu lại được và báo cáo kết quả so sánh | Chưa làm |
| Sản phẩm b | Công cụ demo nhập/thu nhận HTTP request và cảnh báo | 3, 4 | Demo được trên giao diện web: nhập hoặc thu nhận request (dán, điền form, tải file log) và hiện cảnh báo | Chưa làm |

### Metric, ngưỡng — **[ĐÃ CHỐT 14/12/2026]**; Baseline — **[ĐÃ CHỐT 14/12/2026]**

- **Bài toán:** phân loại nhị phân. Nhãn 0 = bình thường, nhãn 1 = có dấu hiệu SQL Injection.
- **Metric kỹ thuật:** Precision, Recall, F1 (lớp tấn công), False Positive Rate, ROC-AUC. Ưu tiên Recall cao nhưng FPR thấp, vì bỏ sót tấn công là nguy hiểm còn cảnh báo nhầm quá nhiều thì công cụ vô dụng.
- **Ngưỡng "đủ tốt" cho MVP:** F1 ≥ 0.95, Recall ≥ 0.95, FPR ≤ 2% trên tập test giữ riêng. Ngưỡng này sẽ chỉnh lại sau khi thấy kết quả baseline.
- **Baseline:** bộ lọc luật (regex / từ khóa SQL như `union select`, `or 1=1`, `--`, `sleep(`). Mô hình ML phải thắng baseline này. Tùy chọn: so thêm với một bộ luật WAF mã nguồn mở nếu còn thời gian.
- **Kiểm tra khái quát hóa:** ngoài tập test cùng nguồn, thử thêm trên một tập từ nguồn khác (cross-dataset) và trên payload đã làm rối (obfuscation) để biết mô hình không chỉ học thuộc.

### Phạm vi: chỉ SQL Injection — **[ĐÃ CHỐT 15/12/2026]**

Đề tài chỉ nói về lỗ hổng SQL Injection. Toàn bộ dự án (dữ liệu, đặc trưng, mô hình, đánh giá, giao diện) chỉ xử lý SQLi. Request thuộc loại tấn công khác (XSS, command injection, ...) có trong bộ dữ liệu sẽ bị loại khỏi tập huấn luyện và đánh giá, không đưa vào nhãn nào.

### Ngoài phạm vi MVP — **[ĐỀ XUẤT]**

- Deep learning (LSTM, Transformer, CNN), chỉ cân nhắc nếu còn thời gian sau MVP.
- Triển khai inline làm WAF/reverse proxy thời gian thực.
- Đăng nhập/phân quyền người dùng, cơ sở dữ liệu lưu lịch sử lâu dài cho công cụ demo.
- Tự động retrain, giám sát production, tối ưu hiệu năng ở quy mô lớn.

### Công cụ demo: giao diện tương tác — **[ĐÃ CHỐT 15/12/2026]**

Người dùng chốt hướng giao diện theo bản demo đã dựng: https://claude.ai/artifact/3sxAbSfv7diaeyivyFgJHu (điểm số trong bản demo do bộ chấm giả lập, chỉ minh họa giao diện).

Ứng dụng web đơn giản (ví dụ Streamlit), chạy cục bộ bằng một lệnh.

**Bắt buộc cho MVP:**
1. **Dán request thô** vào ô nhập, bấm "Kiểm tra".
2. **Tải file log** chứa nhiều request, chạy hàng loạt, xem bảng kết quả, sao chép/tải kết quả.
3. **Mẫu có sẵn:** nút chèn nhanh request bình thường và vài kiểu SQLi để demo.
4. **Kết quả cảnh báo:** nhãn (bình thường / nghi SQLi), % nghi ngờ, mức cảnh báo (trung bình / cao), tô sáng đoạn đáng ngờ, danh sách dấu hiệu phát hiện.
5. **Thanh chỉnh ngưỡng** cảnh báo, kết quả đổi theo ngay.

**Làm thêm nếu còn thời gian:** (6) điền form theo từng phần của request; (7) lịch sử trong phiên.

Ghi chú:
- Đoạn đáng ngờ ở MVP được tô bằng cách nhận ra mẫu SQL quen thuộc (dấu nháy, `--`, `union select`...), không phải giải thích sâu từng quyết định của XGBoost.
- Các mức cảnh báo (trung bình / cao) sẽ định lại theo điểm số thực tế của mô hình thật; trong demo tạm đặt cao ≥ 75%, trung bình từ ngưỡng đến 75%.
- Giao diện thật gọi mô hình XGBoost đã huấn luyện, thay cho bộ chấm giả lập.

Tiêu chí hoàn thành: chạy được từ đầu đến cuối với đủ chức năng 1 đến 5.

## 3. Kế hoạch (Plan)

### Các giai đoạn

- [x] 0. Chuẩn bị: chốt bài toán, metric, baseline, phạm vi (xong 15/12/2026)
- [ ] 1. Dữ liệu và đặc trưng: thu thập, làm sạch, kiểm tra leakage, chia tập, xác định và trích xuất đặc trưng (mục tiêu a)
- [ ] 2. Mô hình: baseline, train và so sánh một số thuật toán, phân tích lỗi, chọn mô hình (mục tiêu b, c)
- [ ] 3. Công cụ: giao diện web tương tác để nhập/thu nhận HTTP request, gọi mô hình, cảnh báo (mục tiêu d)
- [ ] 4. Kiểm thử và tổng hợp: chạy demo end-to-end, viết kết quả thực nghiệm và so sánh
- [ ] 5. Đánh giá và quyết định: tiếp tục / điều chỉnh / dừng

### Mốc thời gian — **[ĐÃ CHỐT]** deadline 5 tuần (15/12/2026 đến 18/01/2027)

| Giai đoạn | Dự kiến bắt đầu | Dự kiến xong | Thực tế |
|---|---|---|---|
| 0. Chuẩn bị | 15/12/2026 | 16/12/2026 | Xong 15/12/2026 |
| 1. Dữ liệu và đặc trưng | 17/12/2026 | 28/12/2026 | Bắt đầu 17/12/2026 (khung code và tài liệu đã dựng) |
| 2. Mô hình | 29/12/2026 | 08/01/2027 | |
| 3. Công cụ demo (giao diện) | 09/01/2027 | 14/01/2027 | |
| 4. Kiểm thử và tổng hợp | 15/01/2027 | 17/01/2027 | |
| 5. Đánh giá và quyết định | 18/01/2027 | 18/01/2027 | |

Lưu ý: lịch rất sát. Để kịp, dựng khung giao diện sớm (có thể song song với giai đoạn 2, dùng mô hình tạm) và giữ phạm vi đúng a–d.

### Rủi ro đã biết — **[ĐỀ XUẤT]**

| Rủi ro | Mức độ | Cách giảm thiểu |
|---|---|---|
| Dataset công khai cũ hoặc tổng hợp, mô hình học "dấu vết" của cách tạo dữ liệu (header, host, độ dài) thay vì dấu hiệu SQLi thật | Cao | Loại các đặc trưng không liên quan đến tấn công, kiểm tra feature importance, test thêm trên dữ liệu nguồn khác |
| Nhãn không khớp: dataset gán "bất thường" nhưng không phải lúc nào cũng là SQLi | Cao | Chỉ giữ request SQLi rõ ràng làm nhãn 1, hoặc gán nhãn lại bằng luật rồi kiểm tay một mẫu |
| Trùng lặp mẫu giữa train và test (data leakage) | Cao | Loại trùng trước khi chia tập, chia stratified |
| Mất cân bằng lớp | Trung bình | Dùng class weight hoặc resampling, đánh giá bằng F1 / PR-AUC thay vì accuracy |
| Kẻ tấn công làm rối payload (encode, comment chèn giữa từ khóa) để né mô hình | Trung bình | Chuẩn hóa: URL-decode nhiều lớp, lowercase, bỏ comment trước khi trích đặc trưng; test bằng payload làm rối |
| Cảnh báo nhầm nhiều (request hợp lệ có ký tự đặc biệt, ví dụ ô tìm kiếm có dấu `'`) | Trung bình | Theo dõi FPR, chỉnh ngưỡng quyết định, phân tích các ca báo nhầm |
| Deadline 5 tuần sát, làm lan man | Cao | Giữ phạm vi MVP đúng a–d, mọi thứ khác để sau |

## 4. Dữ liệu và đặc trưng — **[ĐÃ CHỐT 14/12/2026]**

**Đã chốt:**
- Bài toán là classification (học có giám sát) với dữ liệu có nhãn.
- Bắt buộc dùng: CSIC 2010 và các danh sách payload SQLi công khai. Dữ liệu tự tạo trong lab (DVWA + sqlmap) là tùy chọn, chỉ làm nếu còn thời gian.
- Chỉ giữ request SQLi rõ ràng làm nhãn "tấn công"; các loại tấn công khác (XSS, ...) loại khỏi MVP.
- Chia train / validation / test = 70 / 15 / 15, loại trùng trước khi chia. Nếu bỏ lab, dành riêng một phần payload công khai làm tập test từ nguồn khác (không cho mô hình học trước).
- Link và giấy phép của nguồn dữ liệu cần kiểm tra khi tải.


- **Nguồn dự kiến (cần kiểm tra lại link, giấy phép và định dạng khi tải):**
  - CSIC 2010 HTTP Dataset: request bình thường và bất thường (có SQLi) cho ứng dụng web thương mại điện tử giả lập. Dataset phổ biến cho đề tài kiểu này, có thể dẫn chứng trong báo cáo.
  - Các tập payload SQLi công khai (Kaggle, SecLists, PayloadsAllTheThings) để bổ sung mẫu tấn công đa dạng.
  - Tự sinh dữ liệu trong môi trường lab: chạy ứng dụng có lỗ hổng (ví dụ DVWA) và dùng sqlmap để tạo request tấn công, kèm lưu lượng duyệt web bình thường. Dùng làm tập test độc lập.
- **Quy mô mục tiêu:** vài chục nghìn request, tỷ lệ lớp tấn công không quá lệch (ví dụ 1:1 đến 1:3).
- **Quyền sử dụng / quyền riêng tư:** chỉ dùng dữ liệu công khai hoặc tự sinh trong lab, không dùng log thật chứa thông tin cá nhân. Chỉ tấn công thử trên hệ thống tự dựng.
- **Cách chia tập:** train / validation / test = 70 / 15 / 15, stratified, loại trùng trước khi chia. Giữ thêm một tập test từ nguồn khác (cross-dataset).
- **Đặc trưng — ĐÃ CHỐT 14/12/2026: dùng cả hai nhóm (A: đặc trưng thủ công, B: TF-IDF n-gram ký tự).** Thí nghiệm so sánh ba cấu hình: chỉ A, chỉ B, A+B, trên cùng tập test. Tập trung vào đường dẫn, tham số và body; header (cookie, user-agent) chỉ thêm nếu còn thời gian. Không dùng các đặc trưng chỉ phản ánh cách tạo dữ liệu (tên miền, v.v.). Chi tiết dự kiến (mục tiêu a):
  - Tách request thành các phần: method, URL path, tham số query, body, header quan trọng (Cookie, User-Agent, Content-Type).
  - Chuẩn hóa: URL-decode nhiều lớp, lowercase, chuẩn hóa khoảng trắng và comment.
  - Đặc trưng thủ công: độ dài, số lượng ký tự đặc biệt (`'` `"` `;` `--` `/*` `=` `(` `)`), số từ khóa SQL (`select`, `union`, `insert`, `drop`, `sleep`, `benchmark`, ...), có mẫu tautology (`or 1=1`), có `union select`, có hex, entropy.
  - Đặc trưng văn bản: TF-IDF trên n-gram ký tự (hoặc token) của giá trị tham số.
- **Vấn đề chất lượng đã phát hiện:** _(chưa có)_

## 5. Thí nghiệm mô hình

**Thuật toán — [ĐÃ CHỐT 14/12/2026]:** XGBoost là ứng viên chính (ưu tiên bắt không sót, độ chính xác cao, không cần nhanh). Thi cùng để so sánh (mục tiêu c): Logistic Regression, Linear SVM, Random Forest. Bỏ Naive Bayes; LightGBM là tùy chọn nếu còn thời gian. Người dùng có thể đổi sau.

- Điều kiện thi công bằng: cùng dữ liệu, cùng đặc trưng, cùng tập test; chỉnh tham số trên validation, không đụng test; chạy lại vài lần với các cách chia khác nhau; thi trên 3 cấu hình đặc trưng (chỉ A, chỉ B, A+B).
- Tiêu chí chọn mô hình: (1) Recall cao nhất khi FPR ≤ 2%; (2) F1 và ROC-AUC cao; tốc độ và khả năng giải thích chỉ để tham khảo. Ngưỡng MVP giữ nguyên: Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2%.
- Lưu ý: điểm cao trên CSIC 2010 có thể bị thổi phồng vì dữ liệu tự sinh; điểm trên tập test từ nguồn khác mới là thước đo "không sót" đáng tin hơn. Với XGBoost cần theo dõi validation để tránh học thuộc lòng.

| # | Ngày | Model | Đặc trưng chính | Metric (val) | Ghi chú |
|---|---|---|---|---|---|
| | | | | | |

## 6. Quyết định quan trọng (Decision log)

| Ngày | Quyết định | Lý do | Phương án đã bỏ |
|---|---|---|---|
| 14/12/2026 | Bỏ mục "Người phụ trách" và mục "Nhật ký" khỏi file | Theo yêu cầu của người dùng | |
| 14/12/2026 | Bản MVP phải đủ mục tiêu a–d và sản phẩm a–b | Theo yêu cầu của người dùng (từ đề cương) | |
| 14/12/2026 | Deadline dự án là 5 tuần (15/12/2026 đến 18/01/2027) | Theo yêu cầu của người dùng | Lịch 6 tuần đề xuất trước đó |
| 14/12/2026 | Công cụ demo là giao diện web tương tác (dán request, điền form, tải file log), không làm dòng lệnh | Theo yêu cầu của người dùng | Công cụ dòng lệnh |
| 14/12/2026 | Chốt metric và ngưỡng "đủ tốt": Recall ≥ 95%, F1 ≥ 0,95, FPR ≤ 2% (chỉnh lại nếu kết quả baseline cho thấy không thực tế) | Người dùng đồng ý đề xuất | Dùng accuracy làm thước đo chính (gây hiểu lầm khi lớp mất cân bằng) |
| 14/12/2026 | Chốt baseline: bộ luật cứng khoảng 10–20 mẫu SQLi phổ biến; tùy chọn so thêm với một bộ luật WAF mã nguồn mở nếu còn thời gian | Người dùng đồng ý đề xuất | |
| 14/12/2026 | Chốt dữ liệu: CSIC 2010 + payload công khai là bắt buộc, lab là tùy chọn; lọc chỉ giữ SQLi rõ ràng; chia 70/15/15 | Người dùng đồng ý đề xuất | Chỉ dùng một nguồn dữ liệu; bắt buộc dựng lab |
| 14/12/2026 | Chốt đặc trưng: dùng cả nhóm A (thủ công) và nhóm B (TF-IDF n-gram ký tự), so sánh A / B / A+B | Người dùng đồng ý đề xuất | Chỉ dùng một nhóm; dùng header ngay từ đầu |
| 14/12/2026 | Chốt thuật toán: XGBoost là ứng viên chính; so sánh với Logistic Regression, Linear SVM, Random Forest; chọn mô hình theo Recall cao nhất tại FPR ≤ 2% | Người dùng cần bắt không sót, độ chính xác cao, chấp nhận chậm | Naive Bayes (hay thua); chọn theo tốc độ và khả năng giải thích |
| 15/12/2026 | Chốt giao diện: 5 chức năng bắt buộc (dán request, tải file log, mẫu có sẵn, kết quả cảnh báo, thanh ngưỡng), 2 chức năng làm thêm (form, lịch sử), theo bản demo đã duyệt | Người dùng thử bản demo và chọn dùng hướng này | Công cụ dòng lệnh |
| 15/12/2026 | Hoàn tất giai đoạn 0 (chuẩn bị): đã chốt bài toán, metric, baseline, dữ liệu, đặc trưng, thuật toán, giao diện | Cả 6 phần của kế hoạch MVP đã được người dùng duyệt | |
| 15/12/2026 | Chốt phạm vi: chỉ SQL Injection; loại request của các kiểu tấn công khác khỏi dữ liệu; bỏ dòng "các loại tấn công khác" khỏi danh sách ngoài phạm vi vì đã nằm sẵn trong tên đề tài | Người dùng nhắc tên đề tài chỉ nói về SQL Injection | Giữ XSS và các kiểu tấn công khác làm nhãn riêng hoặc coi là "bình thường" |
| 17/12/2026 | Áp dụng quy trình GitHub: issue → nhánh → commit ký số → PR → CI xanh → review → merge (Squash and merge). Áp cho trưởng nhóm trước, sau đó cả nhóm. Chi tiết trong CONTRIBUTING.md | Người dùng cung cấp hướng dẫn làm việc GitHub của đội | Commit thẳng, không issue |
| 17/12/2026 | Claude và Antigravity chỉ đẩy nhánh; trưởng nhóm tự mở PR và merge. Commit mang tên trưởng nhóm, không ghi tên công cụ AI | Theo yêu cầu người dùng và quy tắc trong hướng dẫn | AI tự tạo PR và merge |
| 17/12/2026 | Repo làm việc: github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple (private, nhóm 4 người: thư mục sandbox/R1 Long, R2 Cường, R3 Linh, R4 Duy Anh). Log đặt ở sandbox/R4/ | Người dùng chỉ định repo và chọn sandbox | Đặt log ở gốc repo |
| 17/12/2026 | Chia việc giữa Claude và Antigravity: Claude viết code khởi đầu, kiểm thử bằng dữ liệu giả, viết tài liệu; Antigravity (trên máy người dùng) làm việc cần internet, dữ liệu thật, chạy lâu, xem giao diện thật | Môi trường của Claude chặn hầu hết trang web ngoài nên không tải được CSIC 2010 và không chạy được trên dữ liệu thật | Claude làm tất cả |
| 17/12/2026 | Phân công nháp (chưa chốt cuối): Long = Dữ liệu; Cường = Đặc trưng rồi giao diện; Linh = Baseline và 3 thuật toán; Duy Anh = XGBoost, ghép giao diện, điều phối | Cần mỗi mảng một người, xem docs/TASKS.md trong repo | |
| 17/12/2026 | Dựng khung dự án trên nhánh starter/project-skeleton: src/sqli (preprocess, data, features, baseline, models, evaluate, train, explain, model_io), app Streamlit, tests, docs/TASKS.md, WORKFLOW.md, ANTIGRAVITY_PROMPTS.md | Để mỗi người mở repo ra là biết cần làm gì | |
| 14/12/2026 | Điền các đề xuất về metric, baseline, dữ liệu, mô hình, mốc thời gian, rủi ro (đánh dấu [ĐỀ XUẤT]) | Người dùng chưa có ý tưởng, Claude đề xuất để người dùng duyệt | |

## 7. Vấn đề và cách giải quyết

| Ngày | Vấn đề | Nguyên nhân | Cách xử lý |
|---|---|---|---|
| 17/12/2026 | Bộ đọc file CSIC 2010 viết theo mô tả phổ biến, chưa thử trên file thật | Claude không tải được dữ liệu (mạng bị chặn) | Long kiểm tra trên file thật, đối chiếu số lượng request với số liệu CSIC, sửa split_requests nếu lệch |
| 17/12/2026 | Nhãn SQLi của request "bất thường" trong CSIC gán bằng luật (looks_like_sqli), mô hình có nguy cơ chỉ học lại luật | CSIC chỉ gán "bất thường", không tách theo loại tấn công | Kiểm tay vài chục mẫu giữ/loại; thêm tập test từ nguồn khác |
| 17/12/2026 | Điểm số trên dữ liệu giả (data/sample) gần 100%, kể cả baseline luật | Dữ liệu giả quá dễ | Không dùng làm kết quả; chỉ để kiểm tra code. Kết quả thật phải chạy trên CSIC 2010 |

## 8. Kết quả cuối cùng

- **Kết quả so với mục tiêu:** _(chưa có)_
- **Bài học rút ra:** _(chưa có)_
- **Bước tiếp theo:** _(chưa có)_
