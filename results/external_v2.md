# Đánh giá `test_external_v2.csv` (nhãn 1 + nhãn 0 thực tế)

- **Commit:** `1fa29f6`
- **Mô hình:** `XGBoost (AB)` (`models/xgb_sqli.joblib`, ngưỡng mô hình = `0.034783`)
- **Số lượng:** 3538 dòng (nhãn 0: 1769, nhãn 1: 1769)

## 1. Thống kê dựng tập `test_external_v2.csv`

```text
[data] benign có 28 dòng khớp has_sql_syntax (giữ nguyên không lọc)
[data] đã bỏ 3 dòng trùng với train/val/test
[data] test ngoài: 3538 dòng -> data/processed/test_external_v2.csv
[data] theo nhãn : {1: 1769, 0: 1769}
[data] theo source: {'benign:burp-parameter-names': 588, 'benign:common': 588, 'benign:names': 588, 'payload:Generic_UnionSelect': 418, 'payload:Generic-SQLi': 152, 'payload:Generic_ErrorBased': 150, 'payload:Auth_Bypass2': 112, 'payload:Generic_TimeBased': 102, 'payload:payloads-sql-blind-MSSQL-INSERT': 95, 'payload:payloads-sql-blind-MySQL-INSERT': 90, 'payload:Auth_Bypass': 78, 'payload:error_based': 75, 'payload:time_blind': 70, 'payload:boolean_blind': 65, 'payload:FUZZDB_Oracle': 53, 'payload:FUZZDB_MySQL-WHERE_Time': 45, 'payload:SQL-Injection': 44, 'payload:sqli.auth.bypass': 42, 'payload:FUZZDB_MSSQL-WHERE_Time': 40, 'payload:Generic-BlindSQLi.fuzzdb': 31, 'payload:FUZZDB_Postgres_Enumeration': 18, 'payload:payloads-sql-blind-MySQL-ORDER_BY': 18, 'payload:stacked_queries': 17, 'payload:FUZZDB_MSSQL': 15, 'payload:FUZZDB_MSSQL_Enumeration': 11, 'payload:inline_query': 8, 'payload:FUZZDB_MYSQL': 6, 'payload:Generic_Fuzz': 6, 'payload:MySQL-SQLi-Login-Bypass.fuzzdb': 5, 'benign:top-usernames-shortlist': 5, 'payload:FUZZDB_MySQL_ReadLocalFiles': 1, 'payload:SQLi_Polyglots': 1, 'payload:SQLi-Polyglots': 1}
```

## 2. Kết quả tổng thể tại 2 ngưỡng

| Ngưỡng | Precision | Recall | F1 | FPR | ROC-AUC | TP | FP | TN | FN |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mô hình (`0.0348`) | 0.9994 | 0.9847 | 0.9920 | 0.0006 | 0.9997 | 1742 | 1 | 1768 | 27 |
| `0.5000` | 1.0000 | 0.8960 | 0.9451 | 0.0000 | 0.9997 | 1585 | 0 | 1769 | 184 |

## 3. FPR theo từng file benign (`source`)

| `source` | Số mẫu | FPR @ 0.0348 | FPR @ 0.5000 | Điểm TB |
|---|---:|---:|---:|---:|
| `benign:burp-parameter-names` | 588 | 0.0000 | 0.0000 | 0.0007 |
| `benign:common` | 588 | 0.0000 | 0.0000 | 0.0008 |
| `benign:names` | 588 | 0.0017 | 0.0000 | 0.0009 |
| `benign:top-usernames-shortlist` | 5 | 0.0000 | 0.0000 | 0.0008 |

## 4. 20 ví dụ nhãn 0 có điểm cao nhất / bị báo nhầm

| # | Điểm | `source` | Request |
|---:|---:|---|---|
| 1 | 0.097425 | `benign:names` | `GET /search?q=l%3Burette HTTP/1.1` |
| 2 | 0.015174 | `benign:common` | `GET /search?q=1999 HTTP/1.1` |
| 3 | 0.014979 | `benign:common` | `GET /search?q=2010 HTTP/1.1` |
| 4 | 0.005471 | `benign:common` | `GET /search?q=token%2Frevoke HTTP/1.1` |
| 5 | 0.003988 | `benign:names` | `GET /search?q=benjam%C3%ADn HTTP/1.1` |
| 6 | 0.003852 | `benign:burp-parameter-names` | `GET /search?q=keep HTTP/1.1` |
| 7 | 0.003389 | `benign:common` | `GET /search?q=2022 HTTP/1.1` |
| 8 | 0.003352 | `benign:names` | `GET /search?q=epifan%C3%ADa HTTP/1.1` |
| 9 | 0.003326 | `benign:common` | `GET /search?q=blocked HTTP/1.1` |
| 10 | 0.003287 | `benign:common` | `GET /search?q=e107_files HTTP/1.1` |
| 11 | 0.003287 | `benign:names` | `GET /search?q=roc%C3%ADo HTTP/1.1` |
| 12 | 0.003257 | `benign:common` | `GET /search?q=2008 HTTP/1.1` |
| 13 | 0.003257 | `benign:common` | `GET /search?q=2003 HTTP/1.1` |
| 14 | 0.002997 | `benign:common` | `GET /search?q=oauth%2Ftoken HTTP/1.1` |
| 15 | 0.002997 | `benign:common` | `GET /search?q=infos.php HTTP/1.1` |
| 16 | 0.002972 | `benign:common` | `GET /search?q=.well-known%2Fstun-key HTTP/1.1` |
| 17 | 0.002874 | `benign:burp-parameter-names` | `GET /search?q=u37 HTTP/1.1` |
| 18 | 0.002766 | `benign:names` | `GET /search?q=keely HTTP/1.1` |
| 19 | 0.002705 | `benign:names` | `GET /search?q=yoke-kee HTTP/1.1` |
| 20 | 0.002678 | `benign:common` | `GET /search?q=admin.php HTTP/1.1` |
