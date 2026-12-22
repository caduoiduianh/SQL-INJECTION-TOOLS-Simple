# Lọc hẹp SR-BH và đánh giá XGBoost AB (#6)

Ngày 22/12/2026 · Mã nguồn `6780a54` · Dữ liệu thật · Một lần chia với seed 42.

**Kết luận.** Trên cùng test mới, FPR giảm từ 2,703% xuống 2,238%, vẫn vượt mục tiêu 2%. Recall và F1 đạt mục tiêu. Trên test cũ, FPR của mô hình mới là 6,122%.

## Quyết định lọc

Sau khi chia tập, `--loc-srbh` chỉ tách mẫu `srbh2020` nhãn 0 thuộc `giong_sqli` vào `srbh_nghi_sai_nhan.jsonl`. Không đổi nhãn. Bộ lọc xét path, query, body và giá trị Cookie sau hai lần giải mã URL và chuyển chữ thường. Nếu khớp cả hai nhóm, ưu tiên `giong_sqli`. Giữ nguyên các regex của `62adea9`.

Nhóm `tan_cong_khac` chỉ được đếm trong manifest và vẫn mang nhãn 0 theo nghĩa “không phải SQLi”. Mẫu đã được nguồn gán nhãn -1 vẫn nằm ngoài ba tập. Xem [quy tắc gán nhãn](../docs/du-lieu/quy_tac_gan_nhan.md#6-gán-nhãn-sr-bh).

## Kiểm tay và lý do thu hẹp

Ghép hai CSV của từng đợt theo `stt`. Mỗi đợt lấy 50 mẫu mỗi nhóm từ train và val, không dùng test. Đợt 1 dùng seed 42. Đợt 2 dùng seed 43, loại các ID đợt 1 và đã bổ sung dấu hiệu SSI. Bảng giữ nguyên nhóm tại thời điểm lấy mẫu.

| Đợt | Nhóm bộ lọc | SQLi | Tấn công khác | Bình thường | Tổng tấn công |
|---|---|---:|---:|---:|---:|
| 1 | giong_sqli | 43 | 4 | 3 | 47/50 |
| 1 | tan_cong_khac | 0 | 36 | 14 | 36/50 |
| 1 | khong_bat | 0 | 8 | 42 | 8/50 |
| 2 | giong_sqli | 48 | 0 | 2 | 48/50 |
| 2 | tan_cong_khac | 0 | 31 | 19 | 31/50 |
| 2 | khong_bat | 0 | 2 | 48 | 2/50 |

Bộ lọc rộng chỉ đạt 83/100 và 79/100 mẫu bị tách là tấn công, dưới yêu cầu 95/100. Riêng nhóm `tan_cong_khac` có 33/100 mẫu bình thường. Trong nhóm `giong_sqli`, 95/100 là tấn công nhưng chỉ 91/100 là SQLi. Đợt 1 đạt 94% và đợt 2 đạt 96% nếu tính mọi tấn công. Tỷ lệ gộp 95% dựa trên chính các mẫu dùng để chốt phạm vi. Cần kiểm độc lập để xác nhận. Lấy mẫu đều theo nhóm nên không thể suy trực tiếp tỷ lệ sai nhãn toàn bộ SR-BH từ bảng này.

## Đối chiếu dữ liệu

| Tập | Cũ | Loại giong_sqli | Giữ tan_cong_khac | Mới | Nhãn 1 trước và sau |
|---|---:|---:|---:|---:|---:|
| Train | 79.694 | 1.635 | 12.390 | 78.059 | 32.634 |
| Val | 26.561 | 668 | 4.266 | 25.893 | 10.877 |
| Test | 26.555 | 623 | 4.153 | 25.932 | 10.874 |

Đã so sánh từng bản ghi trước khi train. Mỗi tập mới có đúng các ID cũ trừ những ID bị tách. Không có ID đổi tập, nhóm hay nhãn. Cả 2.926 bản ghi bị tách khớp bản gốc. Build cảnh báo cụm lớn nhất chiếm 7,9% dữ liệu trước bước chia tập.

## Kết quả ở ngưỡng cố định

Mô hình cũ dùng `models/xgb_sqli.joblib` với ngưỡng 0,034782715141773224. Mô hình mới dùng `models/xgb_sqli_loc.joblib` với ngưỡng 0,038897737860679626. Cả hai là XGBoost AB. Pipeline mới chỉ fit trên train mới. Đã kiểm tra lại ngưỡng mới bằng `best_threshold_at_fpr` trên validation mới với giới hạn FPR 2%. Chỉ làm tròn khi trình bày. Không chỉnh cấu hình, regex hay ngưỡng theo test, external hoặc stress.

| Mô hình | Tập | Ngưỡng | Recall | Precision | F1 | FPR | TP | FP | FN | TN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cũ | Val cũ | 0,03478272 | 0,9988 | 0,9722 | 0,9853 | 1,983% | 10864 | 311 | 13 | 15373 |
| Mới | Val mới | 0,03889774 | 0,9987 | 0,9802 | 0,9894 | 1,458% | 10863 | 219 | 14 | 14797 |
| Cũ | Test cũ | 0,03478272 | 0,9984 | 0,9583 | 0,9780 | 3,010% | 10857 | 472 | 17 | 15209 |
| Cũ | Test mới | 0,03478272 | 0,9984 | 0,9639 | 0,9808 | 2,703% | 10857 | 407 | 17 | 14651 |
| Mới | Test mới | 0,03889774 | 0,9983 | 0,9699 | 0,9839 | 2,238% | 10856 | 337 | 18 | 14721 |
| Mới | Test cũ | 0,03889774 | 0,9983 | 0,9188 | 0,9569 | 6,122% | 10856 | 960 | 18 | 14721 |
| Cũ | External | 0,03478272 | 0,9847 | 0,9994 | 0,9920 | 0,057% | 1742 | 1 | 27 | 1768 |
| Mới | External | 0,03889774 | 0,9836 | 0,9994 | 0,9915 | 0,057% | 1740 | 1 | 29 | 1768 |
| Cũ | Stress 100k | 0,03478272 | 0,9415 | 0,9169 | 0,9290 | 8,536% | 47075 | 4268 | 2925 | 45732 |
| Mới | Stress 100k | 0,03889774 | 0,9408 | 0,9160 | 0,9282 | 8,626% | 47038 | 4313 | 2962 | 45687 |
| Cũ | Stress 97k | 0,03478272 | 0,9415 | 0,9662 | 0,9537 | 3,504% | 47075 | 1647 | 2925 | 45353 |
| Mới | Stress 97k | 0,03889774 | 0,9408 | 0,9655 | 0,9529 | 3,581% | 47038 | 1683 | 2962 | 45317 |

External là `data/external/test_external.csv` (3.538 mẫu). Stress 100k là toàn bộ `data/stress/bo_100k_v2.csv`. Stress 97k là cùng bộ đó sau khi bỏ 3.000 mẫu `ma_sql_hop_le`. Tính các tỷ lệ từ số đếm của `scripts/cham_stress.py` tại ngưỡng mô hình.

### FPR trên test mới

| Nguồn hoặc nhóm | Nhãn 0 | FP cũ | FPR cũ | FP mới | FPR mới |
|---|---:|---:|---:|---:|---:|
| csic2010 | 1834 | 4 | 0,218% | 3 | 0,164% |
| hardneg | 863 | 76 | 8,806% | 57 | 6,605% |
| httpparams | 4680 | 4 | 0,085% | 3 | 0,064% |
| sqli_aug | 0 | 0 | — | 0 | — |
| srbh2020 | 7681 | 323 | 4,205% | 274 | 3,567% |
| SR-BH · tan_cong_khac | 4153 | 89 | 2,143% | 76 | 1,830% |
| SR-BH · còn lại | 3528 | 234 | 6,633% | 198 | 5,612% |

Hai dòng cuối chia nhỏ dòng SR-BH. Mẫu số là số mẫu nhãn 0 trong từng nhóm. Dấu gạch ngang chỉ FPR không xác định vì không có nhãn 0.

## Diễn giải và giới hạn

- Chỉ đổi test, giữ mô hình cũ, FP giảm 65. So sánh hai mô hình trên cùng test mới, FP giảm thêm 70 và FN tăng 1. So sánh này bao gồm cả thay đổi ngưỡng theo validation mới.
- Trong 623 mẫu nhãn 0 bị tách khỏi test, mô hình cũ cảnh báo 65, mô hình mới cảnh báo cả 623 (960 − 337). Điều này giải thích FPR cao trên test cũ. Chưa có nhãn tay độc lập cho 623 mẫu này nên chưa thể kết luận tất cả cảnh báo đó đều đúng.
- SR-BH còn lại tập trung 198/274 FP của nguồn này ở mô hình mới. Nhóm `tan_cong_khac` là nhóm regex, có thể chứa mẫu bình thường. Giữ nhóm này làm thay đổi cách hiểu nhãn 0 so với dữ liệu chỉ chứa lưu lượng lành tính.
- External có thêm 2 FN, FP không đổi. Trên toàn bộ stress, mô hình mới tăng 45 FP và 37 FN. Kết quả chưa cho thấy cải thiện trên hai tập ngoài.
- Bộ lọc tác động cả lên test và chọn theo dấu hiệu nội dung. Dù giữ nguyên split, phân phối test đã đổi. Số liệu từ một seed và hai đợt kiểm tay trên train/val chưa đủ để khẳng định hiệu quả trên dữ liệu chưa từng xem.

## Tái lập

Môi trường dùng XGBoost 3.4.1, scikit-learn 1.10.0 và pandas 3.1.2. Giữ bản cũ và dùng đường dẫn đầu ra mới khi chạy lại. Xem [hướng dẫn dữ liệu](../data/README.md).

```fish
source .venv/bin/activate.fish
set -gx PYTHONPATH src
.venv/bin/python -m sqlidata.build --csic-dir data/raw/csic2010 --httpparams data/raw/HttpParamsDataset/payload_full.csv --srbh data/raw/srbh2020/data_capec_multilabel.csv --hardneg 6000 --sqli-aug 2000 --loc-srbh --out data/processed/loc_srbh
.venv/bin/python -m sqli.train train-xgb --data data/processed/loc_srbh --mode AB --out models/xgb_sqli_loc.joblib
for model in models/xgb_sqli.joblib models/xgb_sqli_loc.joblib
    .venv/bin/python scripts/cham_stress.py --model $model --data data/stress/bo_100k_v2.csv
end
```

Để chấm chéo, nạp từng mô hình bằng `load_detector`, chấm `det.score` trên trường `raw` của hai JSONL test và cột `request` của CSV external. Dùng `metrics_at` với `det.threshold`. Với SR-BH nhãn 0 trên test mới, tách theo `nhom_nghi_sai_nhan` rồi tính FP chia số mẫu nhãn 0.

| File mới | SHA-256 |
|---|---|
| train.jsonl | `697435f3b82286c794dabe755f245cff71807c46d1fa479c5a32fbbd20c915f0` |
| val.jsonl | `a118d4d72d059b9ef2c1c42b1d274fe3329d196db165d55249552ef46c1b4a46` |
| test.jsonl | `0528cda9ec17877f01c71b4f73d1c5e47e0cd6b5b1fbaa38901053bbb48e835c` |
| xgb_sqli_loc.joblib | `6dbb6a9a9d2191109666e2edd7ddb6a51e4ba552682f8c8bfbbb551d0ae2de5a` |
