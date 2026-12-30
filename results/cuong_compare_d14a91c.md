# Issue 9 — So sánh AB Short trên stress v2

Mỗi lần chạy dùng ngưỡng chọn trên validation. Chênh lệch tỷ lệ tính bằng điểm phần trăm.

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
| Recall nhóm `do_cot` | 99.940% | 99.310% | 99.640% | -0.300 |
| Recall nhóm `error` | 100.000% | 100.000% | 100.000% | +0.000 |
| Recall nhóm `khac` | 83.080% | 80.380% | 80.510% | -2.570 |
| Recall nhóm `stacked` | 97.750% | 94.210% | 90.350% | -7.400 |
| Recall nhóm `tautology_boolean` | 96.550% | 96.120% | 96.170% | -0.380 |
| Recall nhóm `time` | 99.950% | 99.840% | 99.940% | -0.010 |
| Recall nhóm `union` | 100.000% | 99.960% | 99.990% | -0.010 |
| FPR nhóm `ky_hieu` | 48.800% | 38.030% | 27.170% | -21.630 |
| FPR nhóm `ma_hoa_2_lop` | 0.030% | 0.470% | 0.700% | +0.670 |
| FPR nhóm `ma_sql_hop_le` | 92.430% | 94.800% | 91.770% | -0.660 |
| FPR nhóm `ten_dau_nhay` | 34.270% | 22.930% | 13.430% | -20.840 |
| FPR nhóm `thuong` | 0.030% | 0.030% | 0.080% | +0.050 |
| FPR nhóm `tu_khoa_sql` | 29.970% | 10.900% | 11.100% | -18.870 |
| FPR nhóm `van_ban_tieng_viet_dai` | 0.000% | 0.000% | 0.000% | +0.000 |
| Recall vị trí `cookie` | 94.860% | 94.000% | 94.030% | -0.830 |
| Recall vị trí `form` | 95.900% | 95.540% | 94.980% | -0.920 |
| Recall vị trí `get` | 96.110% | 95.260% | 95.470% | -0.640 |
| Recall vị trí `json` | 94.370% | 93.000% | 93.630% | -0.740 |
| Recall vị trí `path` | 96.890% | 96.480% | 96.550% | -0.340 |
| FPR vị trí `cookie` | 10.050% | 8.440% | 7.450% | -2.600 |
| FPR vị trí `form` | 12.360% | 10.300% | 7.650% | -4.710 |
| FPR vị trí `get` | 13.380% | 9.790% | 8.110% | -5.270 |
| FPR vị trí `json` | 10.320% | 9.160% | 8.840% | -1.480 |
| FPR vị trí `path` | 15.640% | 12.540% | 11.480% | -4.160 |

Nguồn

- `cuong_stress_before_cd96a3c.md`
- `cuong_stress_context_b14199d.md`
- `cuong_stress_context_v2_d14a91c.md`
