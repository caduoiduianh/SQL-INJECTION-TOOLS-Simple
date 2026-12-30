# Giảm báo nhầm khi phát hiện SQL Injection trong HTTP request

> **Lưu ý:** số liệu đo bằng AB Short trên dữ liệu trước khi lọc SR-BH (trước PR #44). Mô hình cuối dùng ABC Compact kèm mẫu bổ sung (quyết định #27), không dùng V1 hay V2.

## Kết luận cho Issue #9

V2 giảm **1.823 cảnh báo nhầm** (29,53%) so với bản gốc trên stress v2, đồng thời bỏ sót thêm **348** yêu cầu có SQLi. Recall tổng giảm 0,696 điểm phần trăm, trong giới hạn 1 điểm của #9. FPR trên validation đạt 1,894%, còn FPR trên stress là 8,702%.

Đề xuất V2 cho bước đánh giá độc lập vì phiên bản này có ít cảnh báo nhầm nhất trên stress và đạt giới hạn suy giảm recall. V1 có FPR validation thấp hơn V2 ở cùng recall validation. Kết quả hiện tại chưa đủ để kết luận V2 tốt hơn trên dữ liệu mới.

## Phân tích 50 cảnh báo nhầm

Từ các yêu cầu nhãn 0 bị bản gốc cảnh báo, lấy mẫu ngẫu nhiên theo nhóm với seed 42. Mỗi dòng CSV gồm chỉ số dòng gốc, điểm, ngưỡng, 16 đặc trưng thủ công và đóng góp của mô hình. Giá trị đóng góp dương làm tăng điểm trên thang log-odds so với giá trị nền của XGBoost.

| Nhóm | Quan sát trong mẫu |
|---|---|
| Ký hiệu | `comment` có đóng góp dương trong 14/20 ca. Tổng đóng góp TF-IDF dương trong 12/20 ca. |
| Tên có dấu nháy | `quote_count` có đóng góp dương trong 15/15 ca. |
| Văn bản chứa từ khóa SQL | `strong_kw` có đóng góp dương trong 10/15 ca và `weak_kw` trong 5/15 ca. |

Mẫu trên chỉ mô tả các ca đã báo nhầm. FPR từng nhóm được tính trên toàn bộ yêu cầu bình thường của nhóm. Bộ stress không có nhãn `mat_khau` riêng nên chưa thể báo cáo FPR riêng cho mật khẩu.

## Phương pháp

Giữ XGBoost AB Short của #8, kết hợp đặc trưng thủ công và TF-IDF ký tự. Mỗi phiên bản tự chọn ngưỡng tối đa hóa recall với FPR ≤ 2% trên validation. Ngưỡng được giữ nguyên khi chấm stress. Tập test độc lập không tham gia chọn ngưỡng.

| Phiên bản | Cách tạo dữ liệu train | Ngưỡng (làm tròn để hiển thị) |
|---|---|---:|
| Gốc | Dữ liệu đã xử lý của nhóm | 0.02886757 |
| V1 | Sinh mẫu tên, cụm từ và ký hiệu có hậu tố số, loại yêu cầu trùng nguyên văn với train hoặc validation | 0.03112438 |
| V2 | Kết hợp bộ sinh V1 với ngữ cảnh đa dạng hơn, bỏ yêu cầu trùng sau chuẩn hóa | 0.02444176 |

V2 dùng seed 902 cho bộ sinh V1 và 903 cho phần bổ sung. Các chuỗi ký hiệu, tên riêng và cụm từ đời thường được đưa vào khuôn HTTP của dự án. Bước loại trùng dùng nội dung train và validation, không dùng nhãn validation. Chỉ bổ sung mẫu nhãn 0 vào train trong bộ nhớ. Các tệp dữ liệu gốc và cấu hình huấn luyện mặc định được giữ nguyên.

## Kết quả trên 100.000 yêu cầu

Ba cột mã commit lần lượt là bản gốc, V1 và V2 trên nhánh thử nghiệm. Ngoài hai dòng validation, các chỉ số đều lấy từ stress v2 tại ngưỡng đã chọn cho từng mô hình. Cột cuối tính bằng điểm phần trăm, riêng FP và FN tính bằng số yêu cầu.

| Chỉ số | cd96a3c | b14199d | d14a91c | V2 trừ gốc |
|---|---:|---:|---:|---:|
| FPR validation | 1.747% | 1.498% | 1.894% | +0.147 |
| Recall validation | 99.936% | 99.926% | 99.926% | -0.009 |
| FPR tổng | 12.348% | 10.044% | 8.702% | -3.646 |
| Recall tổng | 95.628% | 94.858% | 94.932% | -0.696 |
| F1 | 91.961% | 92.589% | 93.238% | +1.277 |
| FP | 6174 | 5022 | 4351 | -1823 |
| FN | 2186 | 2571 | 2534 | +348 |
| FPR trừ SQL hợp lệ | 7.236% | 4.634% | 3.400% | -3.836 |

FPR = FP / (FP + TN), recall = TP / (TP + FN). Bộ stress gồm 50.000 yêu cầu bình thường và 50.000 yêu cầu có SQLi. Khi tách 3.000 mẫu SQL hợp lệ, mẫu số của FPR còn 47.000. Đây là phép phân tích bổ sung.

### Các nhóm cần theo dõi

| Chỉ số | cd96a3c | b14199d | d14a91c | V2 trừ gốc |
|---|---:|---:|---:|---:|
| Recall nhóm `khac` | 83.080% | 80.380% | 80.510% | -2.570 |
| Recall nhóm `stacked` | 97.750% | 94.210% | 90.350% | -7.400 |
| FPR nhóm `ky_hieu` | 48.800% | 38.030% | 27.170% | -21.630 |
| FPR nhóm `ma_hoa_2_lop` | 0.030% | 0.470% | 0.700% | +0.670 |
| FPR nhóm `ma_sql_hop_le` | 92.430% | 94.800% | 91.770% | -0.660 |
| FPR nhóm `ten_dau_nhay` | 34.270% | 22.930% | 13.430% | -20.840 |
| FPR nhóm `thuong` | 0.030% | 0.030% | 0.080% | +0.050 |
| FPR nhóm `tu_khoa_sql` | 29.970% | 10.900% | 11.100% | -18.870 |
| FPR nhóm `van_ban_tieng_viet_dai` | 0.000% | 0.000% | 0.000% | +0.000 |
| Recall vị trí `cookie` | 94.860% | 94.000% | 94.030% | -0.830 |

## Giới hạn và bước kiểm tra tiếp theo

- Recall nhóm `stacked` giảm 7,40 điểm phần trăm. Cần kiểm tra riêng nhóm này trước khi đưa mô hình vào ứng dụng.
- FPR nhóm mã hóa hai lớp tăng từ 0,03% lên 0,70%. Nhóm SQL hợp lệ vẫn có FPR 91,77% và được giữ trong số liệu tổng.
- Stress v2 đã được dùng để phân tích lỗi và định hướng cải tiến. Cần đánh giá trên tập độc lập trước khi kết luận về khả năng khái quát.

## Tái lập trong Windows CMD

Chạy tại thư mục gốc với môi trường Python đã kích hoạt. Cần có train và validation dạng JSONL trong `data/processed`, bộ `data/stress/bo_100k_v2.csv` và hai báo cáo gốc, V1 trong `results`. Script huấn luyện yêu cầu mã nguồn đã commit và không ghi đè kết quả cùng mã commit.

```cmd
set "PYTHONPATH=%CD%\src"
python -m ruff check src app scripts tests
python -m pytest tests -q
python scripts\cuong9_context_v2.py
```

Để dựng lại bảng từ ba báo cáo đã có mà không huấn luyện lại, chạy:

```cmd
python scripts\compare_context_v2.py results\cuong_stress_context_v2_d14a91c.md
```

## Nguồn số liệu

- [cuong_stress_before_cd96a3c.md](../results/cuong_stress_before_cd96a3c.md)
- [cuong_stress_context_b14199d.md](../results/cuong_stress_context_b14199d.md)
- [cuong_stress_context_v2_d14a91c.md](../results/cuong_stress_context_v2_d14a91c.md)
- [cuong_compare_d14a91c.md](../results/cuong_compare_d14a91c.md)
- [cuong_fp50_cd96a3c.csv](../results/cuong_fp50_cd96a3c.csv)
