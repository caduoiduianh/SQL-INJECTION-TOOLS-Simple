# Changelog

Ghi theo mẫu Keep a Changelog, mục mới nhất ở trên. Phiên bản theo Semantic Versioning.

## [Unreleased]
### Added
- README: ví dụ, định dạng file, ma trận nhầm lẫn, lỗi thường gặp, quyền riêng tư. Thêm `CITATION.cff`.
- `.streamlit/config.toml`: giao diện chỉ mở được từ máy đang chạy, tắt thống kê sử dụng của Streamlit.

## [1.0.0] - 2026-12-31

Kết quả test, chấm một lần: Recall 99,75%, F1 0,9914, FPR 1,08% (`results/ket_qua_cuoi_6f9ad1e.md`).

### Added
- Nhóm đặc trưng C (loại từ nối 2–3) và 12.000 mẫu bổ sung ở cookie, JSON, đường dẫn, form. Cấu hình cuối: XGBoost ABC Compact kèm mẫu bổ sung, seed 42 (quyết định #27, #30).
- Chọn ngưỡng theo từng nguồn trên validation, FPR ≤ 2% ở mỗi nguồn (#10).
- So sánh 4 thuật toán × 4 nhóm đặc trưng trên 5 seed, kèm biểu đồ (`results/so_sanh_mo_hinh_e50918d.md`).
- Tập vàng 300 mẫu gán tay: công cụ `scripts/tap_vang.py` và hướng dẫn gán.
- `scripts/cham_cuoi.py`: chấm test một lần cho cả dự án, có khoảng tin cậy 95%.
- `requirements-v1.txt`: phiên bản thư viện đã dùng để huấn luyện và thử mô hình phát hành.
- 18–21/12/2026: chấm bộ stress theo nhóm và vị trí (`scripts/cham_stress.py`); lọc payload không có cú pháp SQL; tập external đọc đệ quy và có nhãn 0 từ SecLists (quyết định #21).
- File kết quả dùng chung trên repo (quyết định #22): `results/`, `data/external/test_external.csv`, `data/stress/bo_100k_v2.csv`, bản nén `data/processed/*.jsonl.xz` kèm `manifest.json`.
- Đánh giá: thêm cột `pr_auc`; kiểm tra đầu vào; 5 test hồi quy (`tests/test_evaluation_regressions.py`).
- Khối dữ liệu `sqlidata` của R1 (CSIC 2010, SR-BH 2020, HttpParams; loại trùng gần đúng, chia 60/20/20 theo cụm), nguồn tự sinh `hardneg`, tập test nguồn khác từ payload công khai, kết quả tách theo nguồn.
- Quy trình làm việc GitHub: `CONTRIBUTING.md`, `SECURITY.md`, mẫu issue và pull request, CI (lint, test, chạy thử pipeline), `CODEOWNERS`.
- Giấy phép MIT cho mã nguồn (`LICENSE`); dữ liệu bên ngoài theo giấy phép của nguồn gốc.

### Changed
- Lọc mẫu SR-BH nhãn 0 giống SQLi (quyết định #26), đóng băng dữ liệu và đặc trưng ngày 25/12/2026 tại `2d7f368`.
- Giao diện: tiêu đề bảng dấu hiệu bằng tiếng Việt, giữ mức "cao" ở 75% theo điểm trên validation.
- 21/12/2026: baseline luật chọn ngưỡng trên validation như mô hình ML (trước cố định 0,5). Số baseline cũ không còn so sánh được.
- 21/12/2026: giao diện cho kéo ngưỡng từ 1%, hiện ngưỡng đề xuất, tự nạp lại mô hình, ghi rõ 2 giới hạn đã biết.
- Bỏ thư mục `sandbox/` và `docs/ANTIGRAVITY_PROMPTS.md`; thêm `results/README.md` (mục lục kết quả).
- hardneg thêm tên sách có 's và and/or, tiếng Việt chen or/--, ký hiệu, giá trị mã hóa 2 lớp; bỏ nhóm câu hỏi SQL (giới hạn đã biết). Nguồn mới `sqli_aug` (`ORDER BY n`, con số + dấu nháy).
- Bỏ lệnh `sqli.data prepare` (70/15/15); `load_split` đọc jsonl. Phân tích thêm giá trị Cookie.
- Luật gán nhãn CSIC bắt `'OR'a='a`; cú dò `'INJECTED_PARAM` tính là SQLi.

### Removed
- Script thử nghiệm một lần, mã V1/V2 của #9, bản phân công cũ và file kết quả trùng. Xem lại tại commit `58c7b32`.

### Fixed
- `compare` nhiều seed không còn huấn luyện lặp lại theo số tập chấm.
- File CSV tải từ giao diện hiện đúng tiếng Việt khi mở bằng Excel.
- Bỏ tùy chọn Streamlit sắp ngừng hỗ trợ ở bảng kết quả file log.

## [0.1.0] - 2026-12-17
### Added
- Khung dự án: tiền xử lý request, đặc trưng nhóm A và B, baseline luật, 4 thuật toán so sánh, huấn luyện XGBoost,
  giao diện Streamlit, kiểm thử, dữ liệu giả, tài liệu phân công.
