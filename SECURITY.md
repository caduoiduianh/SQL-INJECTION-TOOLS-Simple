# Bảo mật

## Báo lỗ hổng
Không mở issue công khai. Báo riêng qua **Security → Report a vulnerability** của repo, hoặc nhắn trực tiếp trưởng nhóm.

## Bí mật và dữ liệu
- Không commit `.env`, mật khẩu, token, khóa API. Chỉ commit `.env.example` với giá trị giả.
- Không commit dữ liệu gốc (`data/raw`), bản `.jsonl` chưa nén trong `data/processed` và file mô hình (`*.joblib`).
  Bản nén `data/processed/*.jsonl.xz` và tập `data/external/test_external.csv` được phép nằm trên repo.
- Chỉ nạp file mô hình tải từ trang Releases của repo này và đã đối chiếu SHA-256. File `.joblib` có thể chạy mã khi nạp.
- Lỡ đẩy bí mật lên: (1) đổi hoặc thu hồi ngay, (2) báo trưởng nhóm, (3) xóa khỏi mã bằng một PR mới.
  Chỉ dọn lịch sử khi trưởng nhóm quyết, vì việc này viết lại lịch sử của cả nhóm.

## Payload tấn công
Repo chứa mẫu payload SQL Injection để huấn luyện và kiểm thử. Chỉ dùng chúng để thử trên hệ thống do chính mình dựng
(ví dụ DVWA chạy trên máy cá nhân). Không thử lên hệ thống của người khác.
