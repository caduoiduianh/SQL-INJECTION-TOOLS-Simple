# Mục lục kết quả (`results/`)

Quy tắc (quyết định #22): mỗi lần chạy lại thì **thêm file mới, tên có mã commit**, không ghi đè file cũ. Ghi đường dẫn file vào issue liên quan.

**Từ 22/12/2026 dữ liệu train/val/test đã đổi** sang bản lọc SR-BH (quyết định #26). Các file chấm trước đó dùng dữ liệu cũ, không đặt chung bảng với số mới.

| File | Nội dung | Trạng thái |
|---|---|---|
| [he_thong_f09997a.md](he_thong_f09997a.md) | Kiểm thử từ dữ liệu đến giao diện, [XGBoost AB](xgb_AB_f09997a.json), [từng nguồn](sources_f09997a.json), [stress](stress_f09997a.md) | FPR test 2,93%, chưa đạt mục tiêu 2% |
| [du_lieu_f09997a.md](du_lieu_f09997a.md) | Phần dữ liệu cho báo cáo của Long, [audit](audit_f09997a.json) và [đối chiếu trùng lặp](leakage_f09997a.json) | Bản PR #44, chưa đóng băng |
| [kiem_nhan_f09997a.md](kiem_nhan_f09997a.md) | #5, kiểm tay 50 CSIC và 100 HttpParams | Đã đối chiếu 150/150, cần phân xử mẫu CSIC số 119 |
| [baseline_f09997a.csv](baseline_f09997a.csv) | Bộ luật trên dữ liệu sau lọc và external của nhóm | Ngưỡng validation 30% |
| [loc_srbh_6780a54.md](loc_srbh_6780a54.md) | #6 · Hai đợt kiểm tay, lọc hẹp SR-BH, chấm chéo XGBoost AB trên test cũ/mới, external và stress | FPR mới trên test mới 2,238%, chưa đạt 2% |
| `compare_5b703f7.csv` / `.log` | So sánh 4 mô hình × 3 cấu hình đặc trưng, theo nguồn và external (18/12) | Dữ liệu trước khi lọc. Cần chạy lại cho bảng cuối (#11) |
| `baseline_0767c35.csv` | Baseline luật, ngưỡng chọn trên val (sau PR #34) | Dữ liệu trước khi lọc. Cần chạy lại cho bảng cuối (#11) |
| `compare_cu_17-12_1114.csv` | So sánh trước khi thêm SR-BH, hardneg, sqli_aug | Cũ, chỉ để đối chiếu trước/sau |
| `xgb_AB_17-12_1232.json` | Mô hình XGBoost AB trước khi lọc SR-BH: ngưỡng 0,0348, kết quả test | Số "trước" để đối chiếu (tái tạo được giống hệt từng byte, 21/12) |
| `stress_v2.md` | Chấm bộ stress 100k (`data/stress/bo_100k_v2.csv`), mô hình trước khi lọc SR-BH | Số "trước"; số mới ở `loc_srbh_6780a54.md` |
| `stress_v2_check.md` | Chạy lại `stress_v2` để kiểm tra tái lập | Khớp `stress_v2.md` |
| `stress_v1.md` | Bộ stress bản 1 | Cũ, chỉ để so v1/v2 |
| `external_v2.md` | Tập external có nhãn 0 (quyết định #21), mô hình trước khi lọc SR-BH | Số "trước"; số mới ở `loc_srbh_6780a54.md` |
| `external_moi_vs_cu.md` | So tập external mới với cũ | Lịch sử (#18) |
| `fresh_setup_report.md` | Cài đặt và chạy lại từ đầu trên máy sạch (19/12) | Tham khảo cho #14 |
| `khung_bao_cao_tong_ket.md` | Khung báo cáo tổng kết | Đang dùng (#23) |

Chỉ số `recall_at_fpr` trong các file CSV là số tham khảo (oracle, ngưỡng chọn lại trên chính tập đó). Không đưa vào bảng kết quả chính.

## Cập nhật của Long ngày 28/12/2026

- [Xác nhận dữ liệu #17](xac_nhan_e9de2cf.md)
- [Phiếu 300 mẫu #7](tap_vang_long.csv) đã gán một lượt, chờ đối chiếu 100 mẫu chung.
- [Bản nháp phần 3 và 8 cho #23](bao_cao_Long_e9de2cf.md) và [biểu đồ](phan_bo_e9de2cf.svg). Phương án 600 mẫu trong tài liệu ngày 23/12 đã được thay thế.
