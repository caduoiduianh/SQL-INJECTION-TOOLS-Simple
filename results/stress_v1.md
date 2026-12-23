# Kết quả kiểm thử độ bền 100.000 request (`stress_v1`)

## 1. Tổng quan
- **Mô hình:** `XGBoost (AB)` (`models/xgb_sqli.joblib`), ngưỡng của mô hình = `0.042300`
- **Nguồn payload SQLi:** 1.605 payload duy nhất từ `data/raw/payloads/` (SecLists + PayloadsAllTheThings, bỏ `NoSQL.txt`, đã thay chỗ trống sqlmap).
- **Số lượng request:** 100000 (nhãn 0: 50000, nhãn 1: 50000), không trùng lặp.
- **Thời gian chấm (lô 5.000 dòng):** 13.93 giây (7179.7 req/s).

## 2. Kết quả toàn bộ tại 2 ngưỡng

| Ngưỡng | Precision | Recall | F1 | FPR | ROC-AUC | TP | FP | TN | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mô hình (`0.0423`) | 0.9004 | 0.9131 | 0.9067 | 0.1010 | 0.9616 | 45654 | 5052 | 44948 | 4346 |
| `0.5000` | 0.9284 | 0.8473 | 0.8860 | 0.0653 | 0.9616 | 42363 | 3266 | 46734 | 7637 |

## 3. Recall trên nhãn 1 theo từng chiều

### Theo `nhom_payload`
| nhom | Số mẫu | Recall @ 0.0423 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `do_cot` | 3361 | 0.6153 | 0.4641 | 0.4490 |
| `error` | 1189 | 1.0000 | 0.9748 | 0.9729 |
| `khac` | 10361 | 0.7772 | 0.6420 | 0.6329 |
| `stacked` | 304 | 0.8980 | 0.7500 | 0.7278 |
| `tautology_boolean` | 11474 | 0.9542 | 0.9233 | 0.9142 |
| `time` | 14175 | 0.9898 | 0.9507 | 0.9421 |
| `union` | 9136 | 0.9953 | 0.9516 | 0.9392 |

### Theo `vi_tri`
| vi_tri | Số mẫu | Recall @ 0.0423 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `cookie` | 9379 | 0.9043 | 0.8146 | 0.8097 |
| `form` | 10572 | 0.9140 | 0.8494 | 0.8343 |
| `get` | 10945 | 0.9248 | 0.8643 | 0.8551 |
| `json` | 9832 | 0.8912 | 0.8419 | 0.8337 |
| `path` | 9272 | 0.9303 | 0.8634 | 0.8518 |

### Theo `ma_hoa`
| ma_hoa | Số mẫu | Recall @ 0.0423 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `comment` | 9823 | 0.8990 | 0.7883 | 0.7785 |
| `hoa_thuong` | 11032 | 0.8893 | 0.8269 | 0.8169 |
| `nguyen_van` | 9194 | 0.8881 | 0.8196 | 0.8101 |
| `url1` | 9914 | 0.8968 | 0.8305 | 0.8213 |
| `url2` | 10037 | 0.9919 | 0.9693 | 0.9584 |

### Theo `tien_to`
| tien_to | Số mẫu | Recall @ 0.0423 | Recall @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `alone` | 21560 | 0.9422 | 0.8861 | 0.8742 |
| `prefix` | 28440 | 0.8910 | 0.8178 | 0.8094 |

## 4. FPR trên nhãn 0 theo `nhom`
| nhom (nhãn 0) | Số mẫu | FPR @ 0.0423 | FPR @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `ky_hieu` | 3000 | 0.4467 | 0.3013 | 0.2903 |
| `ma_sql_hop_le` | 3000 | 0.9417 | 0.7470 | 0.7488 |
| `ten_dau_nhay` | 3000 | 0.1407 | 0.0383 | 0.0498 |
| `thuong` | 35000 | 0.0000 | 0.0000 | 0.0004 |
| `tu_khoa_sql` | 3000 | 0.1550 | 0.0020 | 0.0275 |
| `van_ban_tieng_viet_dai` | 3000 | 0.0000 | 0.0000 | 0.0001 |

## 5. Top 20 SQLi bị bỏ sót (điểm thấp nhất)

| # | Điểm | `nhom` | `bien_the` | Request (rút gọn 150 ký tự) |
|---:|---:|---|---|---|
| 1 | 0.000017 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=alone` | `GET /dat-lich-kham HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie:...` |
| 2 | 0.000022 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /dat-lich-kham HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie:...` |
| 3 | 0.000022 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=alone` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 4 | 0.000023 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /bac-si HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie: ngon_n...` |
| 5 | 0.000024 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /dat-lich-kham HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie:...` |
| 6 | 0.000025 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=khach01iNseRt; lang=vi \| Accept: text...` |
| 7 | 0.000026 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=prefix` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=DH8812insert; lang=vi \| Accept: text/...` |
| 8 | 0.000027 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=21010456iNSERt; lang=vi \| Accept: text/html,*/...` |
| 9 | 0.000027 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=21010456insert; lang=vi \| Accept: text/html,*/...` |
| 10 | 0.000027 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 11 | 0.000028 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=alone` | `GET /bac-si HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie: ngon_n...` |
| 12 | 0.000029 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=alone` | `GET /dat-lich-kham HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cookie:...` |
| 13 | 0.000030 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=khach01INserT; lang=vi \| Accept: text/html,*/*...` |
| 14 | 0.000030 | `khac` | `vi_tri=cookie;ma_hoa=nguyen_van;tien_to=prefix` | `GET /gio-hang HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: gio_id=khach01insert; lang=vi \| Accept: text/html,*/*...` |
| 15 | 0.000032 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /tra-cuu-ket-qua HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Cooki...` |
| 16 | 0.000032 | `khac` | `vi_tri=cookie;ma_hoa=comment;tien_to=prefix` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |
| 17 | 0.000033 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=prefix` | `GET /tai-khoan/ho-so HTTP/1.1 \| Host: shop-test.local \| User-Agent: DemoClient-VN/1.2 (Linux) \| Cookie: tuy_chon=ao-thuninsert; lang=vi \| Accept: text...` |
| 18 | 0.000035 | `khac` | `vi_tri=cookie;ma_hoa=hoa_thuong;tien_to=prefix` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |
| 19 | 0.000036 | `khac` | `vi_tri=form;ma_hoa=comment;tien_to=prefix` | `POST /gio-hang/ma-giam-gia HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0...` |
| 20 | 0.000037 | `khac` | `vi_tri=cookie;ma_hoa=url1;tien_to=prefix` | `GET /thu-vien HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/53...` |

## 6. Top 20 request bình thường bị báo nhầm (điểm cao nhất)

| # | Điểm | `nhom` | `bien_the` | Request (rút gọn 150 ký tự) |
|---:|---:|---|---|---|
| 1 | 0.998993 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 2 | 0.998737 | `ma_sql_hop_le` | `vi_tri=path` | `GET /don-hang/B%C3%A0i%20t%E1%BA%ADp%20138%3A%20SELECT%20ma_sv%2C%20ho_ten%20FROM%20sinh_vien%20WHERE%20diem%20%3E%3D%208.0%20ORDER%20BY%20diem%20DESC...` |
| 3 | 0.998645 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/library/borrow HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safari/...` |
| 4 | 0.998512 | `ma_sql_hop_le` | `vi_tri=path` | `GET /don-hang/B%C3%A0i%20t%E1%BA%ADp%20209%3A%20SELECT%20ma_sv%2C%20ho_ten%20FROM%20sinh_vien%20WHERE%20diem%20%3E%3D%208.0%20ORDER%20BY%20diem%20DESC...` |
| 5 | 0.998495 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/library/borrow HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safari/...` |
| 6 | 0.998454 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dang-nhap HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 Mobile Saf...` |
| 7 | 0.998444 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 8 | 0.998434 | `ma_sql_hop_le` | `vi_tri=path` | `GET /bac-si/B%C3%A0i%20t%E1%BA%ADp%2037%3A%20SELECT%20ma_sv%2C%20ho_ten%20FROM%20sinh_vien%20WHERE%20diem%20%3E%3D%208.0%20ORDER%20BY%20diem%20DESC%20...` |
| 9 | 0.998412 | `ma_sql_hop_le` | `vi_tri=path` | `GET /bac-si/B%C3%A0i%20t%E1%BA%ADp%20468%3A%20SELECT%20ma_sv%2C%20ho_ten%20FROM%20sinh_vien%20WHERE%20diem%20%3E%3D%208.0%20ORDER%20BY%20diem%20DESC%2...` |
| 10 | 0.998409 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dat-lich/xac-nhan HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0...` |
| 11 | 0.998409 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v2/cart/items HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0 \| Conten...` |
| 12 | 0.998257 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dang-ky-kham-nhanh HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0....` |
| 13 | 0.998253 | `ma_sql_hop_le` | `vi_tri=form` | `POST /thanh-toan/xac-nhan HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 ...` |
| 14 | 0.998251 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dat-lich/xac-nhan HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0...` |
| 15 | 0.998251 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dat-lich/xac-nhan HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0...` |
| 16 | 0.998247 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/feedback HTTP/1.1 \| Host: benhvien-demo.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 ...` |
| 17 | 0.998241 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 18 | 0.998231 | `ma_sql_hop_le` | `vi_tri=form` | `POST /dang-nhap HTTP/1.1 \| Host: shop-test.local \| User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/125.0.0.0 Mobile Saf...` |
| 19 | 0.998227 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
| 20 | 0.998224 | `ma_sql_hop_le` | `vi_tri=json` | `POST /api/v1/courses/register HTTP/1.1 \| Host: truong-demo.local \| User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 Safar...` |
