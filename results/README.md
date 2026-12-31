# Mục lục kết quả (`results/`)

Quy tắc (quyết định #22): mỗi lần chạy lại thì **thêm file mới, tên có mã commit**, không ghi đè file cũ. Ghi đường dẫn file vào issue liên quan.

**Từ 22/12/2026 dữ liệu train/val/test đã đổi** sang bản lọc SR-BH (quyết định #26). Các file chấm trước đó dùng dữ liệu cũ, không đặt chung bảng với số mới.

## Kết quả cuối (v1.0.0)

| File | Nội dung | Trạng thái |
|---|---|---|
| [ket_qua_cuoi_6f9ad1e.md](ket_qua_cuoi_6f9ad1e.md), `.csv` | #12 · **Chấm cuối một lần** mô hình v1.0.0 trên test, external, tập vàng, stress (31/12) | **Số chính thức**. Không chấm lại |
| [phan_tich_ket_qua_cuoi_6f9ad1e.md](phan_tich_ket_qua_cuoi_6f9ad1e.md) | #12 · Đọc kết quả, điểm yếu, cách viết kết luận | **Dùng** cho phần 7, 8 của báo cáo |

## Chọn mô hình, đặc trưng và ngưỡng

| File | Nội dung | Trạng thái |
|---|---|---|
| `thu_nhom_c_chot_025daeb.csv` | #9 · AB và ABC + bổ sung trên nửa stress **để dành**, chấm một lần (25/12) | **Dùng**. Recall 89,8% → 95,6%, FPR 2,06% → 2,27% |
| `thu_nhom_c_025daeb.csv` | #9 · 4 phương án trên validation và nửa stress để xem (25/12) | **Dùng** để giải thích cách chọn |
| `so_cau_hinh_6899d49_697435f3.csv` | #8 · 5 cấu hình đặc trưng của XGBoost trên dữ liệu mới, chỉ validation (24/12) | **Dùng**. AB Compact đứng đầu: recall 99,72%, FPR 0,43% |
| `chon_nguong_xgb_AB_20000_697435f3.csv` | #10 · So 3 cách chọn ngưỡng trên validation, XGBoost AB Compact, 5 phần × 5 seed (chưa chấm test) | **Dùng**. Chốt "theo nguồn 2%": FPR trung bình 0,53%, cao nhất 1,30%, recall thấp nhất 99,31% |
| `compare_val_ABC_b66b79d.csv`, `compare_val_ABC_seed1234_b66b79d.csv` | #11 · 4 mô hình, ABC Compact + mẫu bổ sung, 5 seed, chỉ validation (28/12) | **Dùng** để chọn mô hình |
| `compare_val_A_B_AB_e50918d.csv` | #11 · 4 mô hình × A, B, AB, 5 seed, chỉ validation (29/12) | **Dùng** để so sánh đặc trưng |
| [so_sanh_mo_hinh_e50918d.md](so_sanh_mo_hinh_e50918d.md) | #11 · Bảng tổng hợp, hai biểu đồ và nhận xét | **Dùng** cho phần 5 của báo cáo |

## Dữ liệu và tập vàng

| File | Nội dung | Trạng thái |
|---|---|---|
| [loc_srbh_6780a54.md](loc_srbh_6780a54.md) | #6 · Hai đợt kiểm tay, lọc hẹp SR-BH, chấm chéo XGBoost AB trên test cũ/mới, external và stress | FPR mới trên test mới 2,238%, chưa đạt 2% |
| [bao_cao_Long_e9de2cf.md](bao_cao_Long_e9de2cf.md) | #23 · Nháp báo cáo phần 3 (dữ liệu) và 8 (giới hạn), kèm [biểu đồ](phan_bo_e9de2cf.svg), [audit](audit_f09997a.json), [trùng tham số](leakage_f09997a.json) | **Dùng** |
| [kiem_nhan_f09997a.md](kiem_nhan_f09997a.md) | #5 · Long kiểm tay 150 mẫu nhãn nguồn, [lượt AI rà riêng](ra_ai_f09997a.csv) | **Dùng** |
| [xac_nhan_e9de2cf.md](xac_nhan_e9de2cf.md) | #17 · Đối chiếu mã băm dữ liệu trên máy Long | **Dùng** |
| `tap_vang_long.csv` | #7 · Long gán 300 mẫu, đã soát lại 33 mẫu không rõ (PR #60) | Bản gán gốc của Long. Kappa với Duy Anh: 0,760 lần đầu, 0,739 sau khi soát. **Người gán chéo không mở file này** |
| [tap_vang_phan_xu.md](tap_vang_phan_xu.md), `tap_vang_chot.csv` | #7 · Tập vàng đã chốt: 248 mẫu hai người cùng ý, 52 mẫu lệch do AI phân xử theo quy tắc | **Dùng** để chấm cuối. Kappa 0,739, chưa đạt 0,8 |
| `tap_vang_duyanh.csv`, `tap_vang_duyanh_lan1.csv`, `tap_vang_duyanh_truoc_soat.csv` | #7 · Nhãn của Duy Anh: bản cuối, 100 mẫu lượt 1, 300 mẫu trước khi soát | Để kiểm tra lại kappa |

## Báo cáo

| File | Nội dung | Trạng thái |
|---|---|---|
| `khung_bao_cao_tong_ket.md` | Khung báo cáo tổng kết | Đang dùng (#23) |

## Lịch sử: đo trên dữ liệu hoặc cấu hình cũ

Chỉ dùng để so trước và sau, không đặt chung bảng với số mới.

| File | Nội dung | Trạng thái |
|---|---|---|
| `stress_compact_ffc04ac.md` | AB Compact, ngưỡng theo nguồn, cả bộ stress 100k | Số "trước" của #9 |
| [cuong_compare_d14a91c.md](cuong_compare_d14a91c.md), `cuong_stress_*`, `cuong_fp50_cd96a3c.csv` | #9 · Cường thử thêm mẫu bình thường khó, xem [giải thích](../docs/giam-bao-nham.md) | Dữ liệu trước khi lọc, cấu hình AB Short. Không đưa vào mô hình cuối |
| `compare_5b703f7.csv` | So sánh 4 mô hình × 3 cấu hình đặc trưng, theo nguồn và external (18/12) | Dữ liệu trước khi lọc. Số mới ở `compare_val_*.csv` |
| `baseline_0767c35.csv` | Baseline luật, ngưỡng chọn trên val (sau PR #34) | Dữ liệu trước khi lọc. Số mới ở `compare_val_*.csv` |
| `compare_cu_17-12_1114.csv` | So sánh trước khi thêm SR-BH, hardneg, sqli_aug | Cũ, chỉ để đối chiếu trước/sau |
| `xgb_AB_17-12_1232.json` | Mô hình XGBoost AB trước khi lọc SR-BH: ngưỡng 0,0348, kết quả test | Số "trước" để đối chiếu (tái tạo được giống hệt từng byte, 21/12) |
| `stress_v2.md` | Chấm bộ stress 100k (`data/stress/bo_100k_v2.csv`), mô hình trước khi lọc SR-BH | Số "trước"; số mới ở `loc_srbh_6780a54.md` |
| `stress_v1.md` | Bộ stress bản 1 | Cũ, chỉ để so v1/v2 |
| `external_v2.md` | Tập external có nhãn 0 (quyết định #21), mô hình trước khi lọc SR-BH | Số "trước"; số mới ở `loc_srbh_6780a54.md` |
| `external_moi_vs_cu.md` | So tập external mới với cũ | Lịch sử (#18) |
| `fresh_setup_report.md` | Cài đặt và chạy lại từ đầu trên máy sạch (19/12) | Tham khảo cho #14 |

Chỉ số `recall_at_fpr` trong các file CSV là số tham khảo (oracle, ngưỡng chọn lại trên chính tập đó). Không đưa vào bảng kết quả chính.
