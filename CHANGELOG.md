# Changelog

Ghi theo mẫu Keep a Changelog, mục mới nhất ở trên. Phiên bản theo Semantic Versioning.

## [Unreleased]
### Added
- 18–21/12/2026: chấm bộ stress theo nhóm và vị trí (`scripts/cham_stress.py`); lọc payload không có cú pháp SQL; tập external đọc đệ quy và có nhãn 0 từ SecLists (quyết định #21).
- File kết quả dùng chung trên repo (quyết định #22): `results/`, `data/external/test_external.csv`, `data/stress/bo_100k_v2.csv`, bản nén `data/processed/*.jsonl.xz` kèm `manifest.json`.
- Đánh giá: thêm cột `pr_auc`; kiểm tra đầu vào; 5 test hồi quy (`tests/test_evaluation_regressions.py`).
- Khối dữ liệu `sqlidata` của R1 (CSIC 2010, SR-BH 2020, HttpParams; loại trùng gần đúng, chia 60/20/20 theo cụm), nguồn tự sinh `hardneg`, tập test nguồn khác từ payload công khai, kết quả tách theo nguồn.
- Quy trình làm việc GitHub: `CONTRIBUTING.md`, `SECURITY.md`, mẫu issue và pull request, CI (lint, test, chạy thử pipeline), `CODEOWNERS`.
- Giấy phép MIT cho mã nguồn (`LICENSE`); dữ liệu bên ngoài theo giấy phép của nguồn gốc.

### Changed
- 21/12/2026: baseline luật chọn ngưỡng trên validation như mô hình ML (trước cố định 0,5). Số baseline cũ không còn so sánh được.
- 21/12/2026: giao diện cho kéo ngưỡng từ 1%, hiện ngưỡng đề xuất, tự nạp lại mô hình, ghi rõ 2 giới hạn đã biết.
- Bỏ thư mục `sandbox/` và `docs/ANTIGRAVITY_PROMPTS.md`; thêm `results/README.md` (mục lục kết quả).
- hardneg thêm tên sách có 's và and/or, tiếng Việt chen or/--, ký hiệu, giá trị mã hóa 2 lớp; bỏ nhóm câu hỏi SQL (giới hạn đã biết). Nguồn mới `sqli_aug` (`ORDER BY n`, con số + dấu nháy).
- Bỏ lệnh `sqli.data prepare` (70/15/15); `load_split` đọc jsonl. Phân tích thêm giá trị Cookie.
- Luật gán nhãn CSIC bắt `'OR'a='a`; cú dò `'INJECTED_PARAM` tính là SQLi.

## [0.1.0] - 2026-12-17
### Added
- Khung dự án: tiền xử lý request, đặc trưng nhóm A và B, baseline luật, 4 thuật toán so sánh, huấn luyện XGBoost,
  giao diện Streamlit, kiểm thử, dữ liệu giả, tài liệu phân công.
