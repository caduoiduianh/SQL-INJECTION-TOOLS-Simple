# Kết quả kiểm thử độ bền 100.000 request v2 (`stress_v2`)

## 1. Tổng quan
- **Mô hình:** `XGBoost (AB)` (`models/xgb_sqli.joblib`, train với `--hardneg 6000 --sqli-aug 2000`), ngưỡng của mô hình = `0.034783`
- **Nguồn payload SQLi:** **1.584** payload duy nhất từ `data/raw/payloads/` (đã loại **21** payload chỉ gồm 1 từ khóa đơn lẻ không có cú pháp SQL; bỏ `NoSQL.txt`, đã thay chỗ trống `sqlmap`).
- **Số lượng request:** 100000 (nhãn 0: 50000, nhãn 1: 50000), không trùng lặp; thêm nhóm `ma_hoa_2_lop` (3.000 mẫu).
- **Thời gian chấm (lô 5.000 dòng):** 15.03 giây (6653.8 req/s).

## 2. Kết quả toàn bộ tại 2 ngưỡng (có và không gồm `ma_sql_hop_le`)

| Phạm vi | Ngưỡng | Precision | Recall | F1 | FPR | ROC-AUC | TP | FP | TN | FN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Toàn bộ (100k) | Mô hình (`0.0348`) | 0.9169 | 0.9415 | 0.9290 | 0.0854 | 0.9649 | 47075 | 4268 | 45732 | 2925 |
| Toàn bộ (100k) | `0.5000` | 0.9372 | 0.8335 | 0.8823 | 0.0559 | 0.9649 | 41676 | 2795 | 47205 | 8324 |
| Không gồm `ma_sql_hop_le` (97k) | Mô hình (`0.0348`) | 0.9662 | 0.9415 | 0.9537 | 0.0350 | 0.9846 | 47075 | 1647 | 45353 | 2925 |
| Không gồm `ma_sql_hop_le` (97k) | `0.5000` | 0.9850 | 0.8335 | 0.9029 | 0.0135 | 0.9846 | 41676 | 635 | 46365 | 8324 |

> **Báo cáo riêng nhóm `ma_sql_hop_le` (giới hạn đã biết, 3000 mẫu):** FPR @ `0.0348` = `0.8737`, FPR @ `0.5000` = `0.7200`, điểm TB = `0.7032`.

## 3. So sánh v1 vs v2

| Chỉ số | v1 @ `0.0423` | v2 @ `0.0348` | Chênh (mô hình) | v1 @ `0.5000` | v2 @ `0.5000` | Chênh (`0.5`) |
|---|---:|---:|---:|---:|---:|---:|
| Recall tổng | 0.9131 | 0.9415 | +0.0284 | 0.8473 | 0.8335 | -0.0138 |
| FPR tổng (gồm `ma_sql_hop_le`) | 0.1010 | 0.0854 | -0.0156 | 0.0653 | 0.0559 | -0.0094 |
| FPR tổng (không gồm `ma_sql_hop_le`) | 0.0474 | 0.0350 | -0.0123 | 0.0218 | 0.0135 | -0.0083 |
| Recall `do_cot` | 0.6153 | 0.9681 | +0.3528 | 0.4641 | 0.6996 | +0.2355 |
| Recall `khac` | 0.7772 | 0.7909 | +0.0137 | 0.6420 | 0.5584 | -0.0836 |
| Recall `ma_hoa=nguyen_van` | 0.8881 | 0.9401 | +0.0520 | 0.8196 | 0.8399 | +0.0203 |
| Recall `ma_hoa=url1` | 0.8968 | 0.9430 | +0.0462 | 0.8305 | 0.8483 | +0.0178 |
| Recall `ma_hoa=url2` | 0.9919 | 0.9570 | -0.0349 | 0.9693 | 0.8666 | -0.1027 |
| Recall `ma_hoa=hoa_thuong` | 0.8893 | 0.9363 | +0.0470 | 0.8269 | 0.8330 | +0.0061 |
| Recall `ma_hoa=comment` | 0.8990 | 0.9312 | +0.0322 | 0.7883 | 0.7797 | -0.0086 |
| FPR `thuong` | 0.0000 | 0.0018 | +0.0018 | 0.0000 | 0.0000 | +0.0000 |
| FPR `van_ban_tieng_viet_dai` | 0.0000 | 0.0000 | +0.0000 | 0.0000 | 0.0000 | +0.0000 |
| FPR `ten_dau_nhay` | 0.1407 | 0.0967 | -0.0440 | 0.0383 | 0.0117 | -0.0266 |
| FPR `tu_khoa_sql` | 0.1550 | 0.0713 | -0.0837 | 0.0020 | 0.0000 | -0.0020 |
| FPR `ky_hieu` | 0.4467 | 0.3613 | -0.0854 | 0.3013 | 0.2000 | -0.1013 |
| FPR `ma_sql_hop_le` | 0.9417 | 0.8737 | -0.0680 | 0.7470 | 0.7200 | -0.0270 |
| FPR `ma_hoa_2_lop` | — | 0.0003 | — | — | 0.0000 | — |

## 4. Recall trên nhãn 1 theo từng chiều

### Theo `nhom_payload`
| nhom | Số mẫu | Recall @ 0.0348 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `do_cot` | 3322 | 0.9681 | 0.6996 | 0.6811 |
| `error` | 1122 | 1.0000 | 0.9786 | 0.9695 |
| `khac` | 10398 | 0.7909 | 0.5584 | 0.5637 |
| `stacked` | 311 | 0.9453 | 0.6431 | 0.6471 |
| `tautology_boolean` | 11920 | 0.9576 | 0.8945 | 0.8822 |
| `time` | 14005 | 0.9927 | 0.9342 | 0.9227 |
| `union` | 8922 | 0.9976 | 0.9529 | 0.9228 |

### Theo `vi_tri`
| vi_tri | Số mẫu | Recall @ 0.0348 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `cookie` | 9884 | 0.8985 | 0.7524 | 0.7423 |
| `form` | 10094 | 0.9493 | 0.8389 | 0.8254 |
| `get` | 10167 | 0.9566 | 0.8497 | 0.8407 |
| `json` | 9972 | 0.9392 | 0.8595 | 0.8421 |
| `path` | 9883 | 0.9633 | 0.8662 | 0.8571 |

### Theo `ma_hoa`
| ma_hoa | Số mẫu | Recall @ 0.0348 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `comment` | 9924 | 0.9312 | 0.7797 | 0.7717 |
| `hoa_thuong` | 10221 | 0.9363 | 0.8330 | 0.8224 |
| `nguyen_van` | 9929 | 0.9401 | 0.8399 | 0.8261 |
| `url1` | 9965 | 0.9430 | 0.8483 | 0.8344 |
| `url2` | 9961 | 0.9570 | 0.8666 | 0.8537 |

### Theo `tien_to`
| tien_to | Số mẫu | Recall @ 0.0348 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `alone` | 24482 | 0.9521 | 0.8430 | 0.8313 |
| `prefix` | 25518 | 0.9313 | 0.8244 | 0.8125 |

## 5. FPR trên nhãn 0 theo `nhom`
| nhom (nhãn 0) | Số mẫu | FPR @ 0.0348 | FPR @ 0.5000 | Điểm TB | Ghi chú |
|---|---:|---:|---:|---:|---|
| `ky_hieu` | 3000 | 0.3613 | 0.2000 | 0.2075 |  |
| `ma_hoa_2_lop` | 3000 | 0.0003 | 0.0000 | 0.0020 |  |
| `ma_sql_hop_le` | 3000 | 0.8737 | 0.7200 | 0.7032 | Giới hạn đã biết (câu SQL hoàn chỉnh) |
| `ten_dau_nhay` | 3000 | 0.0967 | 0.0117 | 0.0228 |  |
| `thuong` | 32000 | 0.0018 | 0.0000 | 0.0011 |  |
| `tu_khoa_sql` | 3000 | 0.0713 | 0.0000 | 0.0140 |  |
| `van_ban_tieng_viet_dai` | 3000 | 0.0000 | 0.0000 | 0.0000 |  |

## 6. Top 20 SQLi bị bỏ sót (điểm thấp nhất)

| # | Điểm | `nhom` | `bien_the` | Request (rút gọn 150 ký tự) |
|---:|---:|---|---|---|
| 1 | 0.000016 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=alone` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=21 %; lang=vi \| Accept: text/html,*/*...` |
| 2 | 0.000016 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=alone` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=26 %; lang=vi \| Accept: text/html,*/*...` |
| 3 | 0.000017 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=SP-2026-0126 %; lang=vi \| Accept: tex...` |
| 4 | 0.000026 | `khac` | `vi_tri=cookie;ma_hoa=comment;tien_to=prefix` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 5 | 0.000028 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=prefix` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=ao-thun21%20%25; lang=vi \| Accept: te...` |
| 6 | 0.000032 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=alone` | `GET /thoi-khoa-bieu HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Saf...` |
| 7 | 0.000036 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=SP-2026-0126 %; lang=vi \| Accept: text/html,*/...` |
| 8 | 0.000043 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=SP-2026-0121 %; lang=vi \| Accept: text/html,*/...` |
| 9 | 0.000044 | `tautology_boolean` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=DH8812OR NOT 9160=8065; lang=vi \| Accept: text...` |
| 10 | 0.000047 | `khac` | `vi_tri=cookie;ma_hoa=comment;tien_to=alone` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 11 | 0.000048 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |
| 12 | 0.000051 | `khac` | `vi_tri=cookie;ma_hoa=comment;tien_to=alone` | `GET /dat-lich-kham HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie:...` |
| 13 | 0.000052 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |
| 14 | 0.000054 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |
| 15 | 0.000055 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 16 | 0.000055 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 17 | 0.000056 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=prefix` | `GET /thoi-khoa-bieu HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Saf...` |
| 18 | 0.000057 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=+sqlvuln; lang=vi \| Accept: text/html...` |
| 19 | 0.000057 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 20 | 0.000060 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |

## 7. Top 20 request bình thường bị báo nhầm (điểm cao nhất)

| # | Điểm | `nhom` | `bien_the` | Request (rút gọn 150 ký tự) |
|---:|---:|---|---|---|
| 1 | 0.999843 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 2 | 0.999838 | `ma_sql_hop_le` | `vi_tri=form` | `POST /gio-hang/them HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 Mobile...` |
| 3 | 0.999822 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dang-nhap HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 Mobile Saf...` |
| 4 | 0.999820 | `ma_sql_hop_le` | `vi_tri=form` | `POST /benh-nhan/dang-nhap HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0...` |
| 5 | 0.999808 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/coupons/check HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Con...` |
| 6 | 0.999807 | `ma_sql_hop_le` | `vi_tri=form` | `POST /benh-nhan/dang-nhap HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0...` |
| 7 | 0.999807 | `ma_sql_hop_le` | `vi_tri=form` | `POST /benh-nhan/dang-nhap HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0...` |
| 8 | 0.999796 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 9 | 0.999793 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 10 | 0.999793 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 11 | 0.999788 | `ma_sql_hop_le` | `vi_tri=form` | `POST /gio-hang/ma-giam-gia HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0...` |
| 12 | 0.999783 | `ma_sql_hop_le` | `vi_tri=form` | `POST /sinh-vien/dang-nhap HTTP/1.1 \| Host: truong-demo.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Content-Type: application/x-www-form-urlencoded...` |
| 13 | 0.999740 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 14 | 0.999712 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 15 | 0.999699 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/feedback HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 ...` |
| 16 | 0.999699 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 17 | 0.999693 | `ky_hieu` | `vi_tri=path` | `GET /san-pham/P%40ss%272026%3B%23--%20%23100 HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/6...` |
| 18 | 0.999692 | `ma_sql_hop_le` | `vi_tri=form` | `POST /tai-khoan/cap-nhat HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 M...` |
| 19 | 0.999683 | `ma_sql_hop_le` | `vi_tri=form` | `POST /gio-hang/them HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 Mobile...` |
| 20 | 0.999682 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/orders HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Content-Ty...` |
