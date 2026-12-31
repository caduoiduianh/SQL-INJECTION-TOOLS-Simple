# Quy trình đóng góp

Mọi thay đổi đi đúng một đường:
**issue → nhánh → commit ký số → pull request → CI xanh → review → merge vào main.**

## 7 nguyên tắc
1. **Không ai push thẳng lên `main`.** Mọi thay đổi vào `main` qua pull request.
2. **Mỗi việc có một issue.** Không có issue thì chưa code.
3. **Một pull request làm một việc.** Không gộp sửa lỗi với tính năng mới, không kèm file không liên quan.
4. **Chỉ merge khi CI xanh** và có ít nhất một người khác duyệt.
5. **Commit phải ký số** và ghi mã việc ở dòng cuối (`Refs: #<số issue>`).
6. **Không bao giờ đưa bí mật lên GitHub:** `.env`, mật khẩu, token, khóa API. Với dự án này còn có: **dữ liệu gốc** (`data/raw`), file `data/processed/*.jsonl` chưa nén và **file mô hình** (`*.joblib`).
7. **Ghi, xóa hay gửi gì ra ngoài thì hỏi trước.** Áp dụng cho cả người và trợ lý AI.

```
Issue #12 → Nhánh từ main → Commit ký số → Pull request → CI xanh? → Được duyệt? → Merge vào main
                                   ↑                         │không        │không
                                   └──── sửa, commit tiếp ───┴─────────────┘
```

## Chuẩn bị máy (CachyOS, làm một lần)

```bash
# 1. Git
git config --global user.name "Ho Ten"
git config --global user.email "email-da-xac-minh-tren-github@vidu.com"
git config --global pull.rebase true
git config --global init.defaultBranch main

# 2. Khóa SSH (dùng để push và để ký commit)
ssh-keygen -t ed25519 -C "email-da-xac-minh-tren-github@vidu.com"
gh auth refresh -h github.com -s admin:public_key,admin:ssh_signing_key   # cho phép gh thêm khóa
gh ssh-key add ~/.ssh/id_ed25519.pub --type authentication --title "may-cua-toi"
gh ssh-key add ~/.ssh/id_ed25519.pub --type signing --title "may-cua-toi-ky-so"

# 3. Ký số commit bằng khóa SSH
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true

# 4. Chuyển repo sang SSH và thử ký
cd ~/Documents/SQL-INJECTION-TOOLS-Simple
git remote set-url origin git@github.com:caduoiduianh/SQL-INJECTION-TOOLS-Simple.git
git commit --allow-empty -m "chore: thu ky so"
git log --show-signature -1        # phải thấy "Good ... signature"
git reset --hard HEAD~1            # bỏ commit thử
```
Email phải trùng một email đã xác minh trên GitHub, nếu không commit không hiện **Verified**.
Tài khoản GitHub phải bật xác thực hai lớp (Settings → Password and authentication).

Môi trường Python: xem `README.md` (dùng `.venv`, `pip install -r requirements.txt ruff`).

## Issue
- Tiêu đề: `[Người phụ trách] Động từ + việc`, ví dụ `[Long] Đọc file CSIC 2010 và đối chiếu số lượng`.
  Tên người: `Long`, `Cường`, `Linh`, `Duy Anh`; việc chung cả nhóm ghi `[Nhóm]`.
  **Ai làm thì ghi trong tên issue; vấn đề gì thì do nhãn nói.** Nhãn không chứa tên người.
- Có: mục tiêu 1–3 câu, **tiêu chí xong** dạng `- [ ]`, **phạm vi** (được sửa file nào, không được đụng gì).
- Mỗi issue có **một người chịu trách nhiệm** (Assignee) và mốc (Milestone).
- Việc lớn chia thành nhiều issue, mỗi cái xong trong 1–2 ngày.

Nhãn dùng chung (chỉ nói vấn đề, không gắn người):
- Theo mảng: `data` (dữ liệu), `features` (đặc trưng), `model` (baseline, XGBoost, thuật toán so sánh), `app` (giao diện).
- Loại việc: `bug`, `enhancement`, `documentation`, `infra`.
- Trạng thái: `priority:high`, `blocked`, `good first issue`.

## Nhánh
Tên: `<loại>/<số-issue>-<mô-tả-ngắn-không-dấu>`, chữ thường, nối bằng `-`.

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat/` | Tính năng mới | `feat/12-doc-file-csic` |
| `fix/` | Sửa lỗi | `fix/15-tach-request-post` |
| `exp/` | Thí nghiệm mô hình, đặc trưng | `exp/20-tfidf-ngram-3-6` |
| `docs/` | Chỉ tài liệu | `docs/18-ghi-nguon-du-lieu` |
| `refactor/` | Sắp lại mã, không đổi hành vi | `refactor/tach-patterns` |
| `test/` | Chỉ thêm hoặc sửa test | `test/22-ma-hoa-nhieu-lop` |
| `chore/` | Cấu hình, CI, phụ thuộc | `chore/quy-trinh-github` |

- Tách nhánh từ `main` mới nhất. Không đặt tên theo người.
- Trước khi mở PR: `git fetch` rồi `git rebase --gpg-sign origin/main`.
  Nhánh đã có người khác dùng thì **không rebase**, dùng `git merge origin/main`.
- Đẩy nhánh lên GitHub ngay khi có commit đầu tiên, kể cả khi chưa mở PR.

## Commit
```
<loai>(<pham-vi>): <viec da lam, dong tu o dau, toi da ~72 ky tu>

<tuy chon: vi sao lam, anh huong gi, 1-3 dong>

Refs: #12
```
Loại: `feat`, `fix`, `exp`, `docs`, `test`, `refactor`, `chore`.
Phạm vi: `data`, `features`, `model`, `app`, `docs`, `ci`, `repo`.

Ví dụ:
```
feat(data): doc file CSIC 2010 va loc request SQLi
fix(features): giai ma dung khi tham so co dau +
exp(model): thu XGBoost max_depth 4-8 tren tap validation
```

Quy tắc:
- **Ký số** mọi commit. Dòng cuối `Refs: #<số issue>`.
- Không ghi tên công cụ AI hay dòng `Co-Authored-By` của AI; người commit chịu trách nhiệm về nội dung.
- Thêm file bằng tên cụ thể, xem `git status` trước, tránh `git add .`.
- Không commit dữ liệu thật, file mô hình, `.venv/`, `__pycache__/`.

## Pull request
- Dùng mẫu PR có sẵn: tóm tắt, `Closes #<số>`, cách kiểm thử, kết quả số liệu (với thay đổi mô hình), ảnh (với giao diện).
- Cố giữ dưới khoảng 400 dòng thay đổi. Chưa xong mà muốn người khác xem sớm thì mở **Draft PR**.
- Người mở PR gán ít nhất 1 reviewer và trả lời mọi bình luận.
- Reviewer xem trong 24 giờ làm việc.
- **Cách merge: Squash and merge** (mỗi PR thành đúng một commit trên `main`). Riêng PR dọn dẹp nhiều thư mục thì dùng **Create a merge commit** để giữ từng commit.

Điều kiện merge:
- [ ] CI xanh (lint + test)
- [ ] Ít nhất 1 Approve từ người không phải tác giả
- [ ] Mọi bình luận đã Resolve
- [ ] Nhánh đã cập nhật theo `main`
- [ ] Không kèm dữ liệu thật, file mô hình hay file tạm

## Lệnh kiểm tra trước khi mở PR
```bash
ruff check src app scripts tests
python -m pytest -q
```

## Riêng với thay đổi mô hình và dữ liệu
- Ngưỡng chọn trên **validation**, không bao giờ chỉnh bằng **test**.
- Ghi số liệu thật vào PR (Recall, F1, FPR, ROC-AUC, Recall tại FPR ≤ 2%), kèm lệnh đã chạy. Không bịa số liệu.
- Quyết định quan trọng ghi vào mô tả issue hoặc PR liên quan.
- Kết quả trong `results/` đặt tên có mã commit, không ghi đè file cũ.
- `src/sqli/patterns.py` là nguồn mẫu regex dùng chung: sửa ở đây ảnh hưởng baseline, đặc trưng, bộ lọc nhãn và giao diện.
- Test đã chấm ngày 31/12/2026. Không chấm lại để chọn mô hình hay ngưỡng.
