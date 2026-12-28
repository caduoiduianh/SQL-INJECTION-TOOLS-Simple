# Quy trình tập vàng #7 · cập nhật 28/12/2026

Dùng [hướng dẫn đã hợp nhất tại PR #51](https://github.com/caduoiduianh/SQL-INJECTION-TOOLS-Simple/blob/a65cde021ed11ebcc392a397044d9adfc4b26a69/docs/du-lieu/gold_set_workflow.md). Nhánh R1 giữ công cụ cũ để phục vụ kiểm tay #5. Để đối chiếu tập vàng, chạy trong thư mục làm việc của nhánh `long/7-tap-vang` có công cụ #51 và dữ liệu test đã giải nén.

1. Giữ nguyên phiếu Long. Khi nhận được phiếu Duy Anh, kiểm tra đủ 100 số thứ tự và ID tương ứng với bộ gán chéo trước khi tính.
2. Đặt cả hai phiếu trong `results/`. Đặt `$env:PYTHONPATH="src"` trong PowerShell rồi chạy `python scripts/tap_vang.py so --a long --b duyanh`.
3. Ghi cả hai hệ số Kappa trước khi phân xử. Áp dụng ngưỡng và lưu ý về mẫu 3 trong [data card](data_card.md).
4. Khi đạt ngưỡng, hai người cùng chạy `python scripts/tap_vang.py chot --a long --b duyanh` để xem mẫu lệch và chưa rõ. Chỉ dùng kết quả đã chốt để chấm.

---

## Phụ lục lịch sử · phương án 600 mẫu đã ngừng sử dụng

Các lệnh dưới đây chỉ lưu để tham khảo. Không chạy cho đợt 300 mẫu.

### Tập vàng gán nhãn thủ công

### Phạm vi theo issue #7

Tạo khoảng **600 mẫu từ split `test` của bản dữ liệu đã đóng băng**: khoảng 1/3 ca biên, 1/3 payload làm rối và 1/3 bình thường khó. Ghi seed và lấy mẫu không hoàn lại. Quy tắc gán nhãn đã chốt ở [`quy_tac_gan_nhan.md`](quy_tac_gan_nhan.md).

Bản nháp 1.000 mẫu cùng các bảng 200 mẫu hiện có trong `data/gold/` được tạo theo kế hoạch cũ. Chúng **không thay thế** tập 600 mẫu của #7 và không được dùng để báo điểm cuối. Giữ chúng cục bộ để đối chiếu hoặc loại bỏ sau khi đã xác nhận không cần nữa.

### Tạo phiếu

Từ thư mục gốc của repo, chạy `python scripts/tap_vang.py prepare`.
Script đọc trực tiếp `data/processed/test.jsonl.xz` của PR #44, kiểm tra SHA-256
và tạo thư mục mới `data/gold/issue-7/`. Lệnh dừng nếu thư mục đã tồn tại.
Có thể chỉ định thư mục khác bằng `--out` khi cần gán lại.

- Long điền `r1_label` trong `r1_annotations.csv` (600 dòng).
- Duy Anh chỉ nhận `r2_blind_150.csv` và điền `r2_label` (150 dòng).
- Giữ riêng `manifest.json` chứa seed, tầng, ID gán chéo và trạng thái lúc lấy mẫu.

Mở [phiếu ngoại tuyến](../../scripts/phieu.html), chọn CSV của mình rồi dùng
phím 0, 1 và hai phím mũi tên. Tải CSV thường xuyên để lưu tiến độ và chọn
bản đã tải khi làm tiếp. Có thể kiểm tra số dòng đã điền, ID và nội dung
bằng `python scripts/tap_vang.py check`. Lệnh này không in nhãn của hai người.

Mở CSV dưới dạng UTF-8, giữ nguyên cột `id` và `raw` dưới dạng văn bản.
Mỗi dòng ứng với một request, kể cả khi ô `raw` có nhiều dòng. Đọc toàn bộ
request theo [quy tắc](quy_tac_gan_nhan.md), ghi 0 hoặc 1 và giải thích ca khó
trong `ghi_chu`. Với ca ngoài phạm vi hoặc chưa thống nhất, ghi chú và giữ trống
nhãn để nhóm xử lý trước khi tính điểm. Không xem phiếu của nhau khi đang gán.

### Đối chiếu

Khi cả hai đã gán xong, đặt hai phiếu vào cùng thư mục rồi chạy
`python scripts/tap_vang.py score` (dùng cùng `--out` nếu đã đổi thư mục).
Script kiểm tra ID, nội dung và nhãn, lấy trực tiếp 150 dòng của Long theo ID
trên phiếu của Duy Anh và tính Cohen's kappa. Không cần chép nhãn sang bảng thứ ba.

Nếu kappa dưới 0,8 hoặc không xác định, rà bất đồng, làm rõ quy tắc và gán lại
độc lập. Khi kappa đạt 0,8 trở lên, script xuất `gold.csv` chỉ gồm `id,label`
của 600 mẫu. Giữ nguyên các phiếu gốc để đối chiếu. Cập nhật kappa trong
[data card](data_card.md), thống nhất nơi lưu với Duy Anh và mở PR ghi `Closes #7`.

Các phiếu có request thô chỉ dùng cục bộ, không commit. Khi ghép nhãn đã duyệt
vào dữ liệu chấm, dùng `label_tier = "gold"`. Chỉ dùng để đánh giá.
