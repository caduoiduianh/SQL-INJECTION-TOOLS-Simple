# So sánh `test_external` mới vs cũ (Issue #18)

- **Commit:** `b450046`
- **Mô hình chấm:** `XGBoost (AB)` (`models/xgb_sqli.joblib`, ngưỡng mô hình = `0.034783`)

## 1. Kết quả `python -m sqli.data filter-payloads --payloads data/raw/payloads`

```text
Tổng payload trước: 2254 (duy nhất: 1872)
Tổng payload sau  : 2189 (duy nhất: 1809)
Tổng bị loại      : 65

Số bị loại theo file nguồn:
  payloadsallthethings/Generic_Fuzz.txt: 3/12 (giữ 9)
  payloadsallthethings/SQL-Injection: 18/66 (giữ 48)
  seclists/Generic-SQLi.txt: 43/267 (giữ 224)
  seclists/sqlmap-risk-classified/Medium-Risk-Payloads/stacked_queries.txt: 1/9 (giữ 8)

20 ví dụ bị loại:
   1. [payloadsallthethings/Generic_Fuzz.txt] '1'
   2. [payloadsallthethings/Generic_Fuzz.txt] '[1]'
   3. [payloadsallthethings/Generic_Fuzz.txt] '1\\'
   4. [payloadsallthethings/SQL-Injection] ','
   5. [payloadsallthethings/SQL-Injection] '/'
   6. [payloadsallthethings/SQL-Injection] '//'
   7. [payloadsallthethings/SQL-Injection] '\\'
   8. [payloadsallthethings/SQL-Injection] '\\\\'
   9. [payloadsallthethings/SQL-Injection] ';'
  10. [payloadsallthethings/SQL-Injection] '%00'
  11. [payloadsallthethings/SQL-Injection] '%\t\twildcard attribute indicator'
  12. [payloadsallthethings/SQL-Injection] '@variable\tlocal variable'
  13. [payloadsallthethings/SQL-Injection] '@@variable\tglobal variable'
  14. [payloadsallthethings/SQL-Injection] '1-false'
  15. [payloadsallthethings/SQL-Injection] '1-true'
  16. [payloadsallthethings/SQL-Injection] '1*56'
  17. [payloadsallthethings/SQL-Injection] '-2'
  18. [payloadsallthethings/SQL-Injection] 'Finding the table name'
  19. [payloadsallthethings/SQL-Injection] 'Time-Based:'
  20. [payloadsallthethings/SQL-Injection] 'Comments:'
```

## 2. So sánh số lượng dòng giữa bản cũ và bản mới

| Chỉ số | Giá trị | Ghi chú |
|---|---:|---|
| Số dòng bản cũ (`test_external_cu.csv`) | 300 | nhãn 0: 150, nhãn 1: 150 |
| Số dòng bản mới (`test_external.csv`) | 1775 | nhãn 0: 0, nhãn 1: 1775 |
| Số dòng chung (`request` giống hệt) | 0 | — |
| Số dòng chỉ có ở bản cũ | 300 | Bản cũ bọc HTTP/1.1 `shop-test.local` (5 vị trí) |
| Số dòng chỉ có ở bản mới | 1775 | Bản mới dùng `GET /search?q=... HTTP/1.1` từ `build_external` |

## 3. Phân bố theo cột `source`

### Bản cũ (`test_external_cu.csv`)
| `source` | Số dòng |
|---|---:|
| `antigravity_v1` | 150 |
| `seclists` | 86 |
| `payloadsallthethings` | 64 |

### Bản mới (`test_external.csv`)
| `source` | Số dòng |
|---|---:|
| `payload:Generic_UnionSelect` | 418 |
| `payload:Generic-SQLi` | 158 |
| `payload:Generic_ErrorBased` | 150 |
| `payload:Auth_Bypass2` | 112 |
| `payload:Generic_TimeBased` | 102 |
| `payload:payloads-sql-blind-MSSQL-INSERT` | 95 |
| `payload:payloads-sql-blind-MySQL-INSERT` | 90 |
| `payload:Auth_Bypass` | 78 |
| `payload:error_based` | 75 |
| `payload:time_blind` | 70 |
| `payload:boolean_blind` | 65 |
| `payload:FUZZDB_Oracle` | 53 |
| `payload:FUZZDB_MySQL-WHERE_Time` | 45 |
| `payload:SQL-Injection` | 44 |
| `payload:sqli.auth.bypass` | 42 |
| `payload:FUZZDB_MSSQL-WHERE_Time` | 40 |
| `payload:Generic-BlindSQLi.fuzzdb` | 31 |
| `payload:FUZZDB_Postgres_Enumeration` | 18 |
| `payload:payloads-sql-blind-MySQL-ORDER_BY` | 18 |
| `payload:stacked_queries` | 17 |
| `payload:FUZZDB_MSSQL` | 15 |
| `payload:FUZZDB_MSSQL_Enumeration` | 11 |
| `payload:inline_query` | 8 |
| `payload:FUZZDB_MYSQL` | 6 |
| `payload:Generic_Fuzz` | 6 |
| `payload:MySQL-SQLi-Login-Bypass.fuzzdb` | 5 |
| `payload:FUZZDB_MySQL_ReadLocalFiles` | 1 |
| `payload:SQLi_Polyglots` | 1 |
| `payload:SQLi-Polyglots` | 1 |

## 4. Kết quả chấm bằng `models/xgb_sqli.joblib`

| Tập dữ liệu | Số mẫu nhãn 1 | Recall @ 0.0348 | Recall @ 0.5000 | Điểm TB (nhãn 1) | Ghi chú nhãn 0 |
|---|---:|---:|---:|---:|---|
| Bản cũ (`test_external_cu.csv`) | 150 | 0.9467 | 0.8000 | 0.7947 | FPR @ `0.0348` = `0.1400`, @ `0.5` = `0.0533` (150 mẫu) |
| Bản mới (`test_external.csv`) | 1775 | 0.9825 | 0.8930 | 0.8871 | Không có mẫu nhãn 0 |

## 5. 10 ví dụ chỉ có ở bản cũ

1. `[label=0, source=antigravity_v1]` `GET /api/v2/banners?slot=home_top&device=desktop HTTP/1.1 | Host: shop-test.local | User-Agent: Mozilla/5.0 (Linux; Andr...`
2. `[label=0, source=antigravity_v1]` `GET /api/v2/cart/summary HTTP/1.1 | Host: shop-test.local | User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/...`
3. `[label=0, source=antigravity_v1]` `GET /api/v2/notifications?unread=true&limit=10 HTTP/1.1 | Host: shop-test.local | User-Agent: ShopVN-Mobile/2.4.1 (iOS 1...`
4. `[label=1, source=seclists]` `GET /api/v2/orders/'%20AND%201=utl_inaddr.get_host_address((SELECT%20DISTINCT(granted_role)%20FROM%20(SELECT%20DISTINCT(...`
5. `[label=1, source=seclists]` `GET /api/v2/orders/'%20or%200=0%20%23 HTTP/1.1 | Host: shop-test.local | User-Agent: ShopVN-Mobile/2.4.1 (iOS 17.5) | Ac...`
6. `[label=1, source=seclists]` `GET /api/v2/orders/);waitfor%20delay%20'0:0:__TIME__'-- HTTP/1.1 | Host: shop-test.local | User-Agent: ShopVN-Mobile/2.4...`
7. `[label=1, source=seclists]` `GET /api/v2/orders/0x770061006900740066006F0072002000640065006C00%20... HTTP/1.1 | Host: shop-test.local | User-Agent: S...`
8. `[label=1, source=payloadsallthethings]` `GET /api/v2/orders/AND%207300=7300%20AND%20('pKlZ'='pKlZ HTTP/1.1 | Host: shop-test.local | User-Agent: ShopVN-Mobile/2....`
9. `[label=0, source=antigravity_v1]` `GET /api/v2/orders/ORD-99124 HTTP/1.1 | Host: shop-test.local | User-Agent: Mozilla/5.0 (Linux; Android 14; Pixel 8) App...`
10. `[label=1, source=payloadsallthethings]` `GET /api/v2/orders/ORDER%20BY%2025%23 HTTP/1.1 | Host: shop-test.local | User-Agent: ShopVN-Mobile/2.4.1 (iOS 17.5) | Ac...`

## 6. 10 ví dụ chỉ có ở bản mới

1. `[label=1, source=payload:Generic-SQLi]` `GET /search?q=%18%20or%201%3D1%20-- HTTP/1.1`
2. `[label=1, source=payload:Generic-SQLi]` `GET /search?q=%18%20or%203%3D3%20-- HTTP/1.1`
3. `[label=1, source=payload:SQL-Injection]` `GET /search?q=%22 HTTP/1.1`
4. `[label=1, source=payload:Auth_Bypass]` `GET /search?q=%22%20%22 HTTP/1.1`
5. `[label=1, source=payload:Auth_Bypass2]` `GET /search?q=%22%20%23 HTTP/1.1`
6. `[label=1, source=payload:Auth_Bypass2]` `GET /search?q=%22%20-- HTTP/1.1`
7. `[label=1, source=payload:Auth_Bypass2]` `GET /search?q=%22%20AND%201%3D0%20UNION%20ALL%20SELECT%20%22%22%2C%20%2281dc9bdb52d04dc20036dbd8313ed055 HTTP/1.1`
8. `[label=1, source=payload:SQL-Injection]` `GET /search?q=%22%20OR%20%22%22%20%3D%20%22 HTTP/1.1`
9. `[label=1, source=payload:SQL-Injection]` `GET /search?q=%22%20OR%201%20%3D%201%20--%20- HTTP/1.1`
10. `[label=1, source=payload:FUZZDB_MySQL-WHERE_Time]` `GET /search?q=%22%20and%200%3Dbenchmark%283000000%2CMD5%281%29%29%2520%2523 HTTP/1.1`
