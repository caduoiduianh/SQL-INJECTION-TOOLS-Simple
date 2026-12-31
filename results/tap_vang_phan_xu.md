# Phân xử tập vàng (#7)

Ngày 31/12/2026. Nhãn cuối: [`tap_vang_chot.csv`](tap_vang_chot.csv).

## Cách làm

- Long và Duy Anh mỗi người gán đủ 300 mẫu. Hai người trùng cả 4 nhãn ở 248 mẫu, nhãn đó được giữ nguyên.
- **52 mẫu lệch do AI phân xử theo yêu cầu của trưởng nhóm**, áp [quy tắc gán nhãn](../docs/du-lieu/quy_tac_gan_nhan.md) và bảng [Dễ gán nhầm](../docs/du-lieu/gold_set_workflow.md#dễ-gán-nhầm). Đây không phải kết quả hai người thống nhất với nhau.
- **Người duyệt lại 52 mẫu:** chưa có.

## Độ đồng thuận trước khi phân xử

100 mẫu chung, hai lớp SQLi và không phải SQLi:

| Lần so | Đồng thuận | Kappa |
|---|---:|---:|
| 28/12, sau khi Duy Anh soát lại 137 mẫu dễ nhầm | 88% | **0,760** |
| 31/12, sau khi Long xem lại 33 mẫu "không rõ" | 87% | **0,739** |

Cả hai lần đều **dưới mức 0,8** nhóm đặt ra. Nhóm chưa có người thứ ba gán độc lập.

## Kết quả

| Nhãn | Số mẫu |
|---|---:|
| `sqli` | 158 |
| `binh_thuong` | 84 |
| `tan_cong_khac` | 58 |

Trong 52 mẫu lệch, 48 mẫu chốt theo Long và 4 mẫu theo Duy Anh (2, 114, 239, 281). So với nhãn của Long, chỉ mẫu 2 đổi giữa hai lớp SQLi và không phải SQLi.

## Giới hạn

- Kappa chưa đạt 0,8, nên kết quả trên tập vàng chỉ là số tham khảo bên cạnh test đầy đủ.
- AI phân xử đã thấy nhãn nguồn của một phần mẫu khi kiểm tra trước đó, nên không hoàn toàn độc lập với nhãn nguồn. Điểm của mô hình trên các mẫu này chưa được xem.
- Bảng "Dễ gán nhầm" được bổ sung sau khi xem các chỗ lệch.
- Mẫu 141, 171, 294 chỉ có `Set-cookie: Tamper`, theo quy tắc mục 6 là `binh_thuong`, nhưng cả hai người cùng gán `tan_cong_khac` nên giữ nguyên. Cả hai nhãn đều là "không phải SQLi", không ảnh hưởng kết quả chấm.

## 52 mẫu đã phân xử

"(chung)" là mẫu nằm trong 100 mẫu dùng tính kappa.

| Mẫu | Long | Duy Anh | Chốt | Lý do |
|---:|---|---|---|---|
| 2 (chung) | `sqli` | `binh_thuong` | **`binh_thuong`** | văn bản thường, dấu ; không đóng chuỗi, không có từ khóa SQL (mục 3) |
| 3 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 6 | `sqli` | `binh_thuong` | **`sqli`** | cú dò 'INJECTED_PARAM (mục 3) |
| 8 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | ShellShock () { :;} (bảng Dễ gán nhầm) |
| 18 | `sqli` | `tan_cong_khac` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 23 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 28 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | ShellShock () { :;} (bảng Dễ gán nhầm) |
| 49 (chung) | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 68 | `sqli` | `binh_thuong` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 75 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 81 (chung) | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 82 | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 87 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | ShellShock () { :;} (bảng Dễ gán nhầm) |
| 89 | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 91 (chung) | `tan_cong_khac` | `binh_thuong` | **`tan_cong_khac`** | URL có tên miền dạng số.owasp.org của ZAP (mục 6) |
| 94 | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 97 | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 99 | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 100 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | ShellShock () { :;} (bảng Dễ gán nhầm) |
| 105 (chung) | `sqli` | `binh_thuong` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 109 (chung) | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 114 | `tan_cong_khac` | `binh_thuong` | **`binh_thuong`** | chỉ có Set-cookie: Tamper, nhiễu máy quét (mục 6) |
| 122 | `sqli` | `binh_thuong` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 123 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 137 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 143 (chung) | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 147 (chung) | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 148 | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 157 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 172 | `sqli` | `binh_thuong` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 175 | `sqli` | `binh_thuong` | **`sqli`** | cú dò 'INJECTED_PARAM (mục 3) |
| 188 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 193 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 197 (chung) | `sqli` | `tan_cong_khac` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 201 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 206 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | sleep 15 không có ngoặc là lệnh hệ thống (mục 6) |
| 207 (chung) | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 217 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 223 | `sqli` | `binh_thuong` | **`sqli`** | dấu nháy thừa trong đường dẫn hoặc tham số, payload dò tìm (mục 3) |
| 225 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | ShellShock () { :;} (bảng Dễ gán nhầm) |
| 227 (chung) | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi kèm chú thích -- (mục 2) |
| 230 | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 239 | `tan_cong_khac` | `binh_thuong` | **`binh_thuong`** | chỉ có tham số zap=zaproxy, không có payload (mục 6) |
| 244 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 250 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | sleep 15 không có ngoặc là lệnh hệ thống (mục 6) |
| 259 | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 274 | `sqli` | `binh_thuong` | **`sqli`** | đóng chuỗi rồi thêm điều kiện hoặc câu lệnh SQL (mục 2) |
| 278 | `binh_thuong` | `tan_cong_khac` | **`binh_thuong`** | chỉ có {{ }}, \ hoặc c:\, nhiễu máy quét (mục 6) |
| 281 | `tan_cong_khac` | `binh_thuong` | **`binh_thuong`** | chỉ có Set-cookie: Tamper, nhiễu máy quét (mục 6) |
| 286 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
| 291 | `tan_cong_khac` | `binh_thuong` | **`tan_cong_khac`** | URL có tên miền dạng số.owasp.org của ZAP (mục 6) |
| 296 (chung) | `tan_cong_khac` | `sqli` | **`tan_cong_khac`** | print(chr(...)) là chèn mã PHP, không phải SQL (bảng Dễ gán nhầm) |
