# Tập vàng gán nhãn thủ công

## Phạm vi theo issue #7

Tạo khoảng **600 mẫu từ split `test` của bản dữ liệu đã đóng băng**: khoảng 1/3 ca biên, 1/3 payload làm rối và 1/3 bình thường khó. Ghi seed và lấy mẫu không hoàn lại. Quy tắc gán nhãn đã chốt ở [`quy_tac_gan_nhan.md`](quy_tac_gan_nhan.md).

Bản nháp 1.000 mẫu cùng các bảng 200 mẫu hiện có trong `data/gold/` được tạo theo kế hoạch cũ. Chúng **không thay thế** tập 600 mẫu của #7 và không được dùng để báo điểm cuối. Giữ chúng cục bộ để đối chiếu hoặc loại bỏ sau khi đã xác nhận không cần nữa.

## Tệp làm việc (chỉ local)

- `r1_annotations.csv`: 600 ID, nhãn và lý do ngắn cho ca khó.
- `r1_cross_150.csv`: lượt gán của Long trên 150 ID chọn để gán chéo.
- `r2_blind_150.csv`: cùng 150 ID và nội dung để Duy Anh gán độc lập; không kèm nhãn hoặc tầng của Long.
- `manifest.json`: seed, phân tầng, số lượng và trạng thái.

Các tệp làm việc có thể chứa request thô nên giữ trong `data/gold/` và **không commit**. File kết quả chia sẻ chỉ chứa ID + nhãn vàng, không chứa request thô. Tập vàng chỉ dùng để chấm, không dùng huấn luyện hay chọn ngưỡng.

## Hoàn tất

1. Sau khi dữ liệu được đóng băng, lấy 600 mẫu từ `test.jsonl`; không lấy từ train/validation. Lưu seed, tầng lấy mẫu và ID.
2. Long gán đủ 600 mẫu theo phép thử cốt lõi; ghi một dòng lý do cho ca khó.
3. Duy Anh gán độc lập 150 mẫu, không xem nhãn của Long.
4. Tính Cohen's kappa trên 150 cặp. Chỉ công nhận tập vàng khi lượt gán của Long hoàn tất và kappa ≥ 0,8. Nếu thấp hơn, xem bất đồng, làm rõ quy tắc rồi gán lại độc lập.
5. Lưu file ID + nhãn, cập nhật [`data_card.md`](data_card.md) về cách lấy mẫu, seed, số lượng và kappa. Mở PR ghi `Closes #7`.

```powershell
python -c "import pandas as pd; from sklearn.metrics import cohen_kappa_score; a=pd.read_csv('data/gold/r1_cross_150.csv'); b=pd.read_csv('data/gold/r2_blind_150.csv'); m=a.merge(b,on='id',validate='one_to_one'); assert len(m)==150 and m.r2_label.notna().all(); k=cohen_kappa_score(m.r1_label.astype(int),m.r2_label.astype(int)); print(f'Cohen kappa: {k:.4f}; đạt: {k>=0.8}')"
```
