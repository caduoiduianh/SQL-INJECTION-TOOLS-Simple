# Xác nhận dữ liệu của Long · 28/12/2026

Máy có đủ ba nguồn gốc của #17. Thư mục CSIC 2010 có hai tệp lưu lượng bình thường và một tệp bất thường. SR-BH 2020 có `data_capec_multilabel.csv`. HttpParamsDataset có `payload_full.csv`. Kiểm tra này xác nhận sự hiện diện của tệp nguồn, không xác thực xuất xứ bằng mã băm của nhà phát hành.

## Đối chiếu bản dựng

Đọc lại từng dòng và tính SHA-256 trên nội dung JSONL chưa nén. Cả năm tệp khớp [manifest](../data/processed/manifest.json) ở commit `45c084c` (PR #44). Số liệu dưới đây được kiểm tra lại tại `e9de2cf`. Không có `group_id` chung giữa bất kỳ hai tập train, validation và test.

| Tệp | Số dòng | SHA-256 |
|---|---:|---|
| train.jsonl | 78.059 | `697435f3b82286c794dabe755f245cff71807c46d1fa479c5a32fbbd20c915f0` |
| val.jsonl | 25.893 | `a118d4d72d059b9ef2c1c42b1d274fe3329d196db165d55249552ef46c1b4a46` |
| test.jsonl | 25.932 | `0528cda9ec17877f01c71b4f73d1c5e47e0cd6b5b1fbaa38901053bbb48e835c` |
| other_attack.jsonl | 28.748 | `b9fd7f035832838e7f164000e683ae59afa47d13f1d4aad600ac88f920a82399` |
| srbh_nghi_sai_nhan.jsonl | 2.926 | `e4129de0d514bd27ce1b1b5798104775b13f3753ae2b51782a49d9b8e6e26a0b` |
