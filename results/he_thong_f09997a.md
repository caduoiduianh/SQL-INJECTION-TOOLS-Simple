# Kiểm thử hệ thống ngày 23/12/2026

**Ứng dụng chạy được trên máy Long. Mô hình còn vượt mục tiêu báo nhầm.** Đầu vào là bản PR #44, mã gốc `f09997a` và các sửa đổi cục bộ trong lần kiểm thử này. Nhánh `origin/main` ở `bbf4389` có cùng mã huấn luyện. Chưa đóng băng dữ liệu, chưa dùng tập vàng để chấm.

## Kết quả tại ngưỡng validation

Huấn luyện XGBoost AB trên 78.059 mẫu. Tính lại ngưỡng từ 25.893 mẫu validation cho kết quả trùng với file mô hình, bằng 0,029136989265680313. Giữ nguyên giá trị này khi chấm. Nguồn số liệu gồm [file huấn luyện](xgb_AB_f09997a.json), [kết quả theo nguồn](sources_f09997a.json) và [stress v2](stress_f09997a.md).

| Tập | Số mẫu | Recall | F1 | FPR | Báo nhầm | Bỏ sót |
|---|---:|---:|---:|---:|---:|---:|
| Validation | 25.893 | 99,87% | 98,60% | 1,96% | 294 | 14 |
| Test | 25.932 | 99,85% | 97,94% | **2,93%** | 441 | 16 |
| External | 3.538 | 98,70% | 99,32% | 0,057% | 1 | 23 |
| Stress v2 | 100.000 | 94,49% | 93,00% | 8,73% | 4.363 | 2.753 |
| Stress v2 bỏ nhóm mã SQL hợp lệ | 97.000 | 94,49% | 95,46% | 3,71% | 1.743 | 2.753 |

Với 15.058 mẫu nhãn 0 ở test, để đạt FPR ≤ 2% chỉ được báo nhầm tối đa 301 mẫu. Kết quả thực tế vượt 140 mẫu. Trong 441 ca báo nhầm, SR-BH chiếm 349, hardneg 82, HttpParams 6 và CSIC 4. FPR riêng hardneg là 9,50%. Có 8 ca bỏ sót ở SR-BH và 8 ở sqli_aug.

Trên stress, FPR của nhóm ký hiệu là 37,43%, nhóm mã SQL hợp lệ 87,33%. Recall khi dấu hiệu nằm trong Cookie là 91,60%. External chỉ có một báo nhầm trên 1.769 mẫu nhãn 0 với khuôn đơn giản. Cần giữ riêng các kết quả này.

[Báo cáo trước của nhóm](loc_srbh_6780a54.md) ghi 337 báo nhầm trên cùng test, dùng XGBoost 3.4.1. Máy này chạy 3.5.0. Chưa cô lập nguyên nhân chênh lệch. Cần đối chiếu phiên bản thư viện, cấu hình và môi trường trên cùng dữ liệu trước khi chốt. Việc thử tiêu chí chọn ngưỡng thuộc #10 và phải thực hiện trên validation.

## Lỗi đã xử lý

1. JSONL cũ chỉ có 13.252 / 4.416 / 4.417 mẫu và được ưu tiên hơn bản nén dùng chung. Đã lưu bản cũ trong `data/processed/backup-f09997a/` trên máy Long, khôi phục đủ năm JSONL khớp manifest từ bản dựng sẵn và đối chiếu độc lập ba file nén. Bộ đọc huấn luyện kiểm mã băm khi có manifest và đọc trực tiếp XZ khi thiếu JSONL.
2. File external cục bộ trùng SHA-256 với bản vàng tạm 1.000 mẫu. Đã chuyển file vào thư mục sao lưu và thêm kiểm tra nhãn gold. Khi không có tập ngoài tự dựng, lệnh compare trên data/processed dùng CSV chung. Các lần chấm từng dùng file cũ phải được ghi là chấm trên bản tạm.
3. Khi thiếu mô hình, app dùng ngưỡng cũ 92,50% và bộ nạp dùng 50%. Cả hai hiện dùng ngưỡng 30% tính trên validation sau lọc. [Bộ luật](baseline_f09997a.csv) chỉ đạt recall 69,75%, F1 80,84%, FPR 2,03% trên test. Ngưỡng này chỉ áp dụng khi chạy dự phòng.
4. Đã xử lý cảnh báo pandas khi cột mô tả nguồn trống và đổi tùy chọn chiều rộng bảng Streamlit. Lần chạy thử Logistic Regression còn cảnh báo scikit-learn về solver liblinear. Giữ nguyên thuật toán cho đợt so sánh này.

## Phạm vi xác minh

- Windows, Python 3.13.14, NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, XGBoost 3.5.0 và Streamlit 1.69.0. Dùng môi trường ảo có sẵn. Chưa kiểm thử trên máy sạch độc lập.
- Ruff và pip check đạt. Pytest đạt 251 ca. Thử đủ bốn thuật toán ở chế độ AB trên dữ liệu giả, chấm bộ luật từ thư mục chỉ có XZ, manifest và CSV ngoài. Chạy XGBoost AB trên dữ liệu thật. Chưa chạy lại toàn bộ bảng so sánh 4 thuật toán × 3 nhóm đặc trưng của #11.
- Streamlit AppTest với mô hình thật hiển thị ngưỡng 2,91%, phân biệt hai mẫu có sẵn, xử lý 7 request mẫu với 5 cảnh báo, lọc bảng và đặt lại ngưỡng thành công. Kiểm tra ngoài trình duyệt bằng AppTest.
- [Báo cáo dữ liệu](du_lieu_f09997a.md) ghi kiểm tra cụm, thiên lệch và giới hạn. [Rà #5](kiem_nhan_f09997a.md) và [tập vàng #7](../docs/du-lieu/gold_set_workflow.md) còn cần phiếu đã điền. Phiếu tại thư mục dự án đã được kiểm tra ID và nội dung. Không lưu request thô trong báo cáo.
- Mô hình cục bộ `models/xgb_sqli.joblib` có SHA-256 `03cf78d288c457a09482db7f1a0aeee2810a049e2ce9cc7feab895162895fbb3`.

## Chạy lại trên PowerShell

Từ thư mục gốc dùng tên file đầu ra khác để giữ nguyên kết quả cũ.

```powershell
$env:PYTHONPATH = 'src'
$env:PYTHONUTF8 = '1'
.venv/Scripts/ruff.exe check src app scripts tests
.venv/Scripts/python.exe -m pytest -q tests
.venv/Scripts/python.exe -m sqli.train compare --data data/processed --only-baseline --out .venv/check/baseline_repeat.csv
.venv/Scripts/python.exe -m sqli.train train-xgb --mode AB --data data/processed --out models/repeat.joblib
.venv/Scripts/python.exe scripts/cham_stress.py --model models/repeat.joblib --out .venv/check/stress_repeat.md
.venv/Scripts/python.exe -m scripts.kiem_nhan check
.venv/Scripts/python.exe scripts/tap_vang.py check
```
