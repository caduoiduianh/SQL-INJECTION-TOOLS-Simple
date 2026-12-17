## Tóm tắt
<!-- Thay đổi gì và vì sao, 2–5 gạch đầu dòng -->
-

## Liên kết issue
Closes #

## Cách kiểm thử
<!-- Lệnh đã chạy và các bước thử bằng tay -->
```bash
ruff check src app scripts tests
python -m pytest -q
```

## Kết quả số liệu (nếu đổi dữ liệu, đặc trưng hoặc mô hình)
<!-- Chạy trên dữ liệu nào (data/processed hay data/sample), lệnh nào. Không dùng số liệu trên dữ liệu giả làm kết quả. -->
| Mô hình | Đặc trưng | Recall | F1 | FPR | ROC-AUC | Recall @ FPR ≤ 2% |
|---|---|---|---|---|---|---|
| | | | | | | |

## Ảnh trước/sau (nếu đổi giao diện)

## Checklist
- [ ] CI xanh
- [ ] Có hoặc đã cập nhật test
- [ ] Ngưỡng chọn trên validation, không chỉnh bằng test
- [ ] Không kèm dữ liệu thật, file `*.joblib`, bí mật
- [ ] Đã cập nhật tài liệu, `CHANGELOG.md` nếu cần
- [ ] Commit đã ký số, có `Refs: #<số issue>`
