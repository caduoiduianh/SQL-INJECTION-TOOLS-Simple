# Tập vàng gán nhãn thủ công (#7)

**Quy mô: 300 mẫu, gán chéo 100 mẫu** (quyết định #28, 27/12/2026). Kế hoạch ban đầu là 600 và 150; nhóm dùng phương án dự phòng đã ghi trong `docs/giao-viec/00_Ke_hoach_tong.md` vì thiếu thời gian. Báo cáo phải nêu rõ điều này.

## Cách lấy mẫu

`scripts/tap_vang.py` lấy từ `test.jsonl` đã đóng băng (`0528cda9`), seed 2026, mỗi cụm gần trùng tối đa một mẫu: 100 ca biên, 100 payload làm rối, 100 bình thường khó. Máy nào có đúng file test cũng ra cùng 300 mẫu, không cần gửi file cho nhau.

Mẫu được bốc có chủ đích để lấy ca khó, nên **điểm trên tập vàng không đại diện cho toàn bộ test**. Nhóm "bình thường khó" bốc theo nhãn gốc 0, hai nhóm kia theo nhãn gốc 1; người gán không được biết.

## Các bước

```
xz -dkf data/processed/test.jsonl.xz
python scripts/tap_vang.py gan --nguoi long             # gán đủ 300 mẫu
python scripts/tap_vang.py gan --nguoi duyanh --cheo    # người khác gán độc lập 100 mẫu chung
python scripts/tap_vang.py so --a long --b duyanh       # mức đồng thuận, kappa
python scripts/tap_vang.py chot --a long --b duyanh     # cùng xem ca lệch, chốt nhãn cuối
```

Fish: `set -gx PYTHONPATH src`. PowerShell: `$env:PYTHONPATH="src"`. Bash: `export PYTHONPATH=src`.

- Gán theo [`quy_tac_gan_nhan.md`](quy_tac_gan_nhan.md). Mỗi phím được lưu ngay vào `results/tap_vang_<tên>.csv`, chạy lại thì làm tiếp.
- Không mở file nhãn của người kia, không tra nhãn gốc hay điểm mô hình trước khi gán xong.
- Kappa "SQLi hay không phải SQLi" phải ≥ 0,8 thì mới chốt. Thấp hơn thì xem ca lệch, làm rõ quy tắc rồi gán lại độc lập. **Ghi kappa trước khi thảo luận**, không tính lại sau khi sửa.
- Khi chấm: `sqli` = 1, `tan_cong_khac` và `binh_thuong` = 0, bỏ `khong_ro`. Tập vàng chỉ dùng để chấm, không dùng huấn luyện hay chọn ngưỡng.

File trong `results/` chỉ có mã mẫu, nhãn và ghi chú, không có request.

## Dễ gán nhầm

Đọc cả request theo [quy tắc gán nhãn](quy_tac_gan_nhan.md). Xem ngữ cảnh để phân biệt hàm SQL với lệnh hệ thống hoặc từ xuất hiện trong văn bản.

| Dấu hiệu | Nhãn tay | Cách phân biệt |
|---|---|---|
| `sleep(...)`, `benchmark(...)`, `waitfor delay` | `sqli` | Gây trễ trong SQL. Phân biệt với lệnh hệ thống `sleep <số>` sau ký tự lệnh. |
| `regexp_substring(repeat(...))`, `utl_inaddr`, `extractvalue`, `convert(int, ...)`, `iif` | `sqli` | Các hàm hoặc biểu thức SQL trong payload. |
| `chr()\|\|chr()`, `and <số>=<số>`, `(select ...)`, `group by <số>`, `order by <số>` | `sqli` | Nối ký tự, thêm điều kiện, truy vấn con hoặc dò cột. |
| ShellShock, SSI `<!--#exec`, `${...}`, `print(chr(...))`, `/etc/passwd` | `tan_cong_khac` | Phân biệt `print(chr(...))` với phép nối ký tự trong SQL. |
| Chỉ có `{{ ... }}` | `binh_thuong` | Không có dấu hiệu tấn công nào khác. |
| `'INJECTED_PARAM` ở bất kỳ tham số nào, kể cả nút bấm `B1` | `sqli` | Cú dò của máy quét Paros, đã chốt trong quy tắc mục 3. Đọc hết body vì nó thường nằm cuối. |
| `'OR'a='a`, `AND 1=1`, `delete from`, `insert into` trong một tham số | `sqli` | Đổi điều kiện hoặc thêm câu lệnh. Đọc hết các tham số, đừng dừng ở cái đầu. |
| Dấu nháy thừa: `'`, `1'`, `1\'`, `'"`, kể cả nằm trong đường dẫn | `sqli` | Payload dò tìm. Tên riêng như `O'Brien` thì `binh_thuong`. |
| `() { :;}; /bin/sleep 15` | `tan_cong_khac` | ShellShock. `sleep` ở đây là lệnh hệ thống, không có ngoặc. |

## Soát lại các dạng dễ nhầm

`python scripts/tap_vang.py soat --nguoi <tên>` hỏi lại mọi mẫu thuộc các dạng trên, không hiện nhãn cũ. Mẫu được chọn theo chữ trong request, không theo nhãn gốc, nên không kéo tập vàng về phía nhãn nguồn. Chỉ soát một lần, trước khi so với người thứ hai. Danh sách dạng được soạn sau khi xem các chỗ lệch với nhãn nguồn, báo cáo phải nêu điều này.
