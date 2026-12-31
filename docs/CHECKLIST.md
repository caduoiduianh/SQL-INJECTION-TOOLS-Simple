# Checklist từng ngày

> Cập nhật 31/12/2026. Chấm test cuối và phát hành v1.0.0 dời sang 02/01/2027 để chờ chốt tập vàng. Lịch: hoàn thành **31/12/2026** (đóng băng dữ liệu + đặc trưng **28/12**) · kiểm thử và sửa lỗi **01–10/01/2027** · nghiệm thu **11–18/01/2027**.
> Chi tiết từng việc: xem issue có số tương ứng và `docs/giao-viec/`.

**Cách đánh dấu:** xong việc nào thì đổi `- [ ]` thành `- [x]` và ghi số PR hoặc link bình luận bên cạnh. Sửa thẳng trên GitHub (nút bút chì) hoặc qua PR. Chưa xong đúng ngày thì **không xóa dòng**, ghi thêm `→ dời sang dd/mm, lý do: ...`.

**Việc hằng ngày của Duy Anh** (không ghi lại từng ngày): xem issue và PR mới, review và merge PR đạt yêu cầu, nhắc người trễ hạn.

---

## Tuần 1: 21/12 – 27/12

### Thứ Hai 21/12
- [x] **Duy Anh** · Chốt 4 câu quy tắc gán nhãn (#4, quyết định #23)
- [x] **Duy Anh** · Đưa file dùng chung lên repo (PR #32, #33), sửa đánh giá (PR #34), dọn repo (PR #36)
- [x] **Cường** · Giao diện #13 (PR #30, đã merge)
- [ ] **Long** · #4: đọc quyết định, có ý kiến thì bình luận
- [x] **Long** · #5: 50+50 mẫu SR-BH (PR #42, thay PR #31 đã đóng). 50 mẫu CSIC `other_attack` xong ở PR #56
- [x] **Long** · #17: bình luận xác nhận đã có đủ dữ liệu gốc (có SR-BH) (`results/xac_nhan_e9de2cf.md`, PR #56)
- [ ] **Cường** · #17: bình luận xác nhận đã có `bo_100k_v2.csv` và giải nén được `*.jsonl.xz`
- [ ] **Linh** · #28: lấy tập external mới, bình luận "đã có file"
- [ ] **Linh** · #29: đọc quyết định #21, bình luận đồng ý hoặc góp ý

### Thứ Ba 22/12
- [x] **Cường, Linh** · #4: hết hạn góp ý, không ai phản đối, đã đóng
- [x] **Linh** · #11 bản 1: nhận xét `results/compare_5b703f7.csv` và `results/baseline_0767c35.csv` (bình luận ở #10, 23/12)
- [x] **Cường** · #8: có số A / B / AB trên dữ liệu trước khi lọc (PR #39, chờ sửa)
- [x] **Long** · #6: tìm hiểu xung đột nhãn SR-BH và chỉ số meta-only AUC (PR #42)
- [x] **Duy Anh** · #6: kiểm tay 300 mẫu, lọc SR-BH nhãn 0 giống SQLi, thay dữ liệu trên `main` (PR #43, #44, quyết định #26)
- [x] **Duy Anh** · #23: gửi khung báo cáo, phân công phần viết (23/12, trễ 1 ngày)

### Thứ Tư 23/12
- [x] **Cường, Duy Anh** · #8: cấu hình AB Compact (PR #39). Duy Anh chạy lại 5 cấu hình trên dữ liệu mới (24/12), Compact vẫn đứng đầu
- [x] **Long** · #5: rà 50 mẫu CSIC trong `other_attack.jsonl` (PR #56)
- [x] **Linh** · #10: chọn ngưỡng "theo nguồn 2%" trên validation (PR #47)

### Thứ Năm 24/12
- [x] **Long** · #6: kết luận trong `docs/du-lieu/R1-SRBH-xung-dot.md`; đã bổ sung số sau khi lọc
- [x] **Duy Anh** (nhận từ Cường 25/12) · #9: đo lại với ngưỡng mới, thêm nhóm đặc trưng C và mẫu bổ sung cookie, JSON (quyết định #27)
- [x] **Duy Anh** · Review và merge #8

### Thứ Sáu 25/12
- [ ] **Long** · #7: bắt đầu lập tập vàng theo quy tắc đã chốt → dời sang 27/12, giảm còn 300 mẫu (quyết định #28), dùng `scripts/tap_vang.py`
- [x] **Duy Anh** · #9: chấm nửa stress để dành một lần, recall 89,8% → 95,6%
- [x] **Linh** · #10: chạy thử trên dữ liệu thật (PR #47)

### Thứ Bảy 26/12
- [x] **Linh** · #10: mở PR (PR #47). FPR test phải đo tại ngưỡng chọn trên val, không dùng `recall_at_fpr`
- [x] **Duy Anh** · Review và merge #10 nếu đạt (PR #47)

### Chủ Nhật 27/12
- [x] **Duy Anh** · #9: mở PR, kèm kết quả stress trước/sau (25/12)
- [x] **Duy Anh** · Kiểm tra đủ điều kiện đóng băng: #5, #8, #9, #10 đã merge chưa

---

## Tuần 2: 28/12 – 31/12

### Thứ Hai 28/12: ĐÓNG BĂNG DỮ LIỆU VÀ ĐẶC TRƯNG
- [x] **Duy Anh** · (đóng băng sớm 25/12 tại `2d7f368`) #22: dựng lại dữ liệu **có `--loc-srbh`**, ghi mã commit + mã băm trong `manifest.json`, báo cả nhóm. Từ đây không sửa dữ liệu, đặc trưng
- [x] **Duy Anh** · Đưa bản nén dữ liệu mới lên repo: không cần, dựng lại ra đúng 4 mã băm cũ

### Thứ Ba 29/12
- [x] **Long, Duy Anh** · #7: tập vàng xong (PR #56, #60), 52 mẫu lệch do AI phân xử 31/12. Kappa 0,739, chưa đạt 0,8
- [x] **Duy Anh** (nhận từ Linh) · #11: chạy so sánh cuối trên dữ liệu đã đóng băng, chỉ validation (PR #54, #55, #57)

### Thứ Tư 30/12
- [x] **Duy Anh** (nhận từ Linh) · #11 bản cuối: bảng so sánh, 5 seed, biểu đồ, kết luận chọn mô hình (PR #59). Chấm trên tập vàng chuyển sang #12
- [ ] **Duy Anh** · Review và merge #7, #11 → #11 xong, #7 chờ chốt

### Thứ Năm 31/12: HOÀN THÀNH
- [ ] **Duy Anh** · #12: mô hình cuối đã huấn luyện 30/12 (`xgb_cuoi_96916ed`), chấm cuối một lần → dời sang 02/01, lý do: chờ chốt tập vàng
- [x] **Duy Anh** · #12: chạy app với mô hình cuối, chốt mức "cao" ở 75%, kiểm tra các chức năng, chụp ảnh (31/12)
- [ ] **Cả nhóm** · Từ đây không thêm tính năng mới

---

## Giai đoạn 2: Kiểm thử và sửa lỗi 01/01 – 10/01

- [ ] **02/01 · Duy Anh** · Chấm cuối một lần, điền số vào `README.md`, phát hành v1.0.0 kèm file mô hình
- [ ] **01–03/01 · Duy Anh** · #14: cài đặt và chạy lại từ đầu trên máy sạch, ghi `results/fresh_setup_<mã commit>.md`
- [ ] **01–03/01 · Cả nhóm** · Mỗi người chạy lại phần của mình trên `main` mới nhất, báo lỗi bằng issue
- [ ] **04/01 · Cả nhóm** · Sửa hết lỗi đã báo (mỗi lỗi một PR)
- [ ] **05/01 · Long** · Bản nháp phần báo cáo: dữ liệu, gán nhãn, tập vàng
- [ ] **05/01 · Cường** · Bản nháp phần báo cáo: đặc trưng, giao diện
- [ ] **05/01 · Linh** · Bản nháp phần báo cáo: so sánh thuật toán, chọn ngưỡng
- [ ] **05/01 · Duy Anh** · Bản nháp phần báo cáo: mở đầu, mô hình cuối, kiểm thử độ bền
- [ ] **08/01 · Duy Anh** · Ghép báo cáo, kiểm tra mọi số liệu trích từ `results/` (có mã commit)
- [ ] **09/01 · Cả nhóm** · Đọc chéo báo cáo, sửa
- [ ] **10/01 · Duy Anh** · Chốt số liệu, bản nháp báo cáo đủ các phần

---

## Giai đoạn 3: Nghiệm thu 11/01 – 18/01

- [ ] **11/01 · Duy Anh** · Slide trình bày + kịch bản demo
- [ ] **12/01 · Cả nhóm** · Tập trình bày, demo thử trên máy sẽ dùng thật
- [ ] **13–15/01 · Cả nhóm** · Trình bày và demo với thầy, ghi lại góp ý thành issue
- [ ] **16–17/01 · Cả nhóm** · Sửa theo góp ý
- [ ] **18/01 · Duy Anh** · Nộp bản cuối (báo cáo, code, kết quả)
