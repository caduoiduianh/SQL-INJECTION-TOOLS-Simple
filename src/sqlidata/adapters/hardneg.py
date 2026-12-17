"""Mẫu bình thường "khó" (hard negatives) do nhóm tự sinh -> Sample (nhãn BENIGN).

Vì sao cần: CSIC, HttpParams, SR-BH gần như không có request hợp lệ nào trông giống SQLi.
Thiếu loại này, mô hình học mẹo "có dấu nháy / có chữ select là tấn công" và FPR đo được
không phản ánh thực tế (tên O'Brien, tìm kiếm tiếng Việt, câu hỏi về SQL trên diễn đàn...).

Theo phép thử cốt lõi trong docs/du-lieu/quy_tac_gan_nhan.md: giá trị KHÔNG đóng chuỗi để đổi
cấu trúc truy vấn -> BENIGN. Dấu nháy đứng trong tên riêng / từ viết tắt tiếng Anh là BENIGN.

Cách cấy vào request: dùng lại httpparams.embed (khuôn bốc theo hash của giá trị, độc lập nhãn),
nên khuôn của hardneg cùng phân phối với khuôn HttpParams.
attack_family = "hardneg:<nhóm>" để báo cáo FPR theo từng nhóm.

Tất định: cùng seed và cùng n luôn ra cùng dữ liệu.
"""
from __future__ import annotations

import random
from urllib.parse import quote

from ..rawhttp import parse_raw
from ..schema import BENIGN, Sample
from .httpparams import embed

APOS_NAMES = ["O'Brien", "O'Connor", "O'Neil", "O'Reilly", "O'Hara", "O'Malley", "D'Angelo", "D'Amico",
              "D'Souza", "D'Arcy", "d'Artagnan", "d'Albars", "L'Oréal", "L'Occitane", "Ng'ang'a", "Mc'Kay",
              "Shaquille O'Neal", "Conan O'Brien", "Dolores O'Riordan", "Sinéad O'Connor", "Jean d'Ormesson",
              "Giovanni D'Alessandro", "Ma'ruf", "Ta'izz", "Hawai'i", "Côte d'Ivoire", "Val d'Isère"]
EN_CONTRACTIONS = ["it's", "don't", "can't", "won't", "I'm", "you're", "we've", "Bob's Burgers",
                   "Macy's", "McDonald's", "Kellogg's", "Domino's Pizza", "children's books", "rock 'n' roll",
                   "Levi's 501", "Wendy's", "Trader Joe's", "Lay's chips", "Moody's report", "St. John's"]
VN_WORDS = ["áo khoác nam", "giày thể thao nữ", "điện thoại Samsung", "sữa rửa mặt", "nồi cơm điện",
            "bàn phím cơ", "tai nghe bluetooth", "váy công sở", "laptop gaming", "máy lọc không khí",
            "son môi", "balo đi học", "đồng hồ nam", "kem chống nắng", "quạt điều hòa", "sách tiếng Anh",
            "cà phê sữa đá", "bánh mì thịt", "phở bò", "trà sữa trân châu", "vé máy bay Hà Nội Sài Gòn",
            "khách sạn Đà Nẵng", "thuê xe máy", "học lập trình Python", "tuyển dụng kế toán"]
VN_NAMES = ["Nguyễn Văn An", "Trần Thị Bích", "Lê Hoàng Long", "Phạm Minh Châu", "Hoàng Đức Anh",
            "Bùi Thu Hà", "Đặng Quốc Cường", "Vũ Ngọc Linh", "Ngô Thanh Tùng", "Đỗ Mai Phương",
            "Huỳnh Gia Bảo", "Phan Thảo Vy", "Võ Thành Đạt", "Dương Khánh Ly", "Lý Tiểu Long"]
VN_ADDR = ["12 Lê Lợi, Quận 1, TP.HCM", "45/3 Nguyễn Trãi, Thanh Xuân, Hà Nội", "Số 7 ngõ 23 Phố Huế",
           "Kiệt 15 Hùng Vương, Huế", "Tổ 4, ấp Bình An, Long An", "Lô B2-05 KCN Sóng Thần",
           "Căn hộ 12A-03, chung cư Sunrise", "Thôn Đông, xã Phú Mỹ, huyện Phú Vang"]
SQL_WORDS_BENIGN = ["select size L", "select your country", "drop shipping", "drop down menu", "union jack flag",
                    "union station", "European Union", "insert coin", "insert picture", "update profile",
                    "update firmware", "delete account help", "from Hanoi to Saigon", "where to buy", "where is my order",
                    "order by price", "order by newest", "group by color", "table for two", "join our team",
                    "having fun", "create account", "alter ego", "exec summary", "null and void",
                    "1 or 2 apples", "black or white", "salt and pepper", "rock and roll", "tom and jerry",
                    "true or false quiz", "yes or no", "AND-1 Thailand", "OR-tools", "values of life",
                    "case study", "like new", "between friends", "sleep mask", "benchmark laptop 2026",
                    "char siu", "count down", "sum up", "chọn size L", "xóa tài khoản", "cập nhật thông tin",
                    "bàn cho 2 người", "mua hoặc thuê", "có hay không"]
SQL_QUESTIONS = ["cách dùng select trong sql", "select * from là gì", "học sql union", "sql injection là gì",
                 "how to write a select statement", "mysql order by desc", "khác nhau giữa where và having",
                 "postgres drop table if exists syntax", "tutorial insert into", "join 3 bảng sql"]
SYMBOLS = ["50% off", "C# và C++", "2+2=4", "a=b", "x > y", "1/2 cup", "#1 best seller", "size: M; color: red",
           "-- giảm giá --", "*** hot deal ***", "(miễn phí ship)", "[HOT] iPhone", "email@example.com",
           "https://shop.vn/sp?id=12", "giá 1.500.000đ", "100.000 - 200.000", "@username", "tag #summer",
           "\"best price\"", "'quoted text'", "say \"hello\"", "5' 11\" tall", "12'6\" board", "Ø 20mm",
           "a; b; c", "1;2;3", "a -- b", "/* note */", "R&D team", "Q&A", "TP. HCM", "Sài Gòn 'xưa'"]
PASSWORDS_CHARS = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%^&*()-_=+;:'\",.?/"
FREE_TEXT = ["Giao hàng giờ hành chính, gọi trước 15'", "Shop ơi cho mình hỏi size 40 còn không?",
             "Sản phẩm tốt, đóng gói cẩn thận. 5 sao!", "Mình muốn đổi màu đen -> trắng được không ạ",
             "I'd like to order 2 items, please", "Don't ring the bell; baby's sleeping",
             "Hàng nhận được bị móp 1 góc :(", "Ghi chú: để ở bảo vệ, tòa B", "Please leave it at the door, I'm out",
             "Order #1234 hasn't arrived yet", "Can I pay by card or cash?", "Có xuất hóa đơn VAT không?"]

# Bổ sung 17/12/2026 sau kiểm thử 100.000 mẫu: tên sách/phim tiếng Anh có 's và and/or bị báo nhầm (ví dụ 91%).
BOOK_TITLES = ["Alice's Adventures in Wonderland", "Schindler's List", "Ender's Game", "Charlotte's Web",
               "Gulliver's Travels", "The Hitchhiker's Guide to the Galaxy", "Ocean's Eleven", "Sophie's World",
               "The Handmaid's Tale", "Angela's Ashes", "Bridget Jones's Diary", "The Queen's Gambit",
               "Pride and Prejudice", "War and Peace", "Crime and Punishment", "Sense and Sensibility",
               "Of Mice and Men", "The Old Man and the Sea", "Romeo and Juliet", "Beauty and the Beast",
               "To Be or Not to Be", "Now or Never", "Truth or Dare", "Dungeons and Dragons", "Black or White"]
TITLE_SUFFIX = ["", " pdf", " review", " tóm tắt", " bản tiếng Việt", " and sequel", " or similar books",
                " chapter 1", " (2nd edition)", " - nhận xét", " audiobook", " 'bản đặc biệt'"]
# Tiếng Việt chen chữ or/and/-- như người dùng thật hay gõ (ví dụ "1 or 2 câu -- cảm ơn" bị báo nhầm 95%).
VN_OR_TEXT = ["mua {a} or {b} cái được không", "size {s} or {t} còn hàng không", "lấy {a} hoặc {b} hộp nhé",
              "giao sáng or chiều đều được", "màu đen and trắng mỗi màu {a} cái", "{a} or {b} người đi cùng",
              "đặt {a} phòng -- cảm ơn shop", "-- ghi chú: giao giờ hành chính --", "ok shop -- mình chờ nhé",
              "{a}={a} là đúng rồi", "{a} + {b} = {c} đúng không ạ", "chọn {a} trong {b} món", "1 or 2 ngày nữa ghé lấy"]
SYMBOLS_MORE = ["C++ vs C# -- so sánh", "giá: 1.299.000đ (-10%)", "mã: VN#2026/12", "A/B testing; v2.1",
                "x != y && y >= 0", "key=value; path=/", "user's guide (v3)", "rock 'n' roll; jazz",
                "50% off -- hôm nay", "N'Golo Kanté", "O'Reilly Media; 2026", "#hashtag; @mention", "a--b--c",
                "~/projects/app's code", "'' rỗng", "\"\" rỗng", "1 = 1 (toán lớp 1)", "đơn #123; #124; #125"]

SUFFIX_EN = ["", " near me", " review", " 2026", " menu", " opening hours", " coupon", " size chart",
             " giá", " ở đâu", " Hà Nội", " TP.HCM", " official store", " vs others"]

CATEGORIES = {
    "ten_dau_nhay": lambda r: r.choice(APOS_NAMES) + r.choice(["", " " + r.choice(VN_NAMES).split()[0]]),
    "tieng_anh_dau_nhay": lambda r: r.choice(EN_CONTRACTIONS) + r.choice(SUFFIX_EN),
    "tieng_viet": lambda r: r.choice([r.choice(VN_WORDS), r.choice(VN_NAMES), r.choice(VN_ADDR),
                                      r.choice(VN_WORDS) + " giá rẻ", r.choice(VN_WORDS) + " " + r.choice(VN_ADDR).split(",")[-1].strip()]),
    "tu_khoa_sql_vo_hai": lambda r: r.choice(SQL_WORDS_BENIGN) + r.choice(["", " " + r.choice(["online", "giá tốt", "2026", "near me", "là gì"])]),
    "ky_hieu": lambda r: r.choice(SYMBOLS) + r.choice(["", " " + r.choice(VN_WORDS)]),
    "mat_khau": lambda r: "".join(r.choice(PASSWORDS_CHARS) for _ in range(r.randint(8, 16))),
    "ten_sach_dau_nhay": lambda r: r.choice(BOOK_TITLES) + r.choice(TITLE_SUFFIX),
    "tieng_viet_or": lambda r: r.choice(VN_OR_TEXT).format(a=r.randint(1, 9), b=r.randint(2, 12),
                                                          c=r.randint(3, 20), s=r.choice("SML"), t=r.choice(["L", "XL", "XXL"])),
    "ky_hieu_them": lambda r: r.choice(SYMBOLS_MORE) + r.choice(["", " " + r.choice(VN_WORDS), " 2026", " ?"]),
    # Giá trị bình thường bị mã hóa URL 2 lớp: chống mẹo "thấy %25 là tấn công" (kiểm thử 100k: url2 bắt 99% so với 89% nguyên văn).
    # quote() ở đây là lớp 1, embed() mã hóa thêm lớp 2.
    "ma_hoa_2_lop": lambda r: quote(CATEGORIES[r.choice(_PLAIN)](r), safe=""),
    "van_ban_tu_do": lambda r: r.choice(["", "Chào shop, ", "Hi, ", "Dạ ", "Note: "]) + r.choice(FREE_TEXT)
    + r.choice(["", " - " + r.choice(VN_NAMES), " Thanks!", " Cảm ơn ạ", " (gọi " + str(r.randint(900, 999)) + "xxx)"]),
}

# Các nhóm dùng làm nguồn cho ma_hoa_2_lop (giá trị thường, chưa mã hóa).
_PLAIN = [k for k in CATEGORIES if k != "ma_hoa_2_lop"]
# Nhóm cau_hoi_sql (câu hỏi về SQL) đã bỏ 17/12/2026: code SQL hợp lệ là giới hạn đã biết, không đưa vào dữ liệu học
# (docs/du-lieu/quy_tac_gan_nhan.md mục 3). SQL_QUESTIONS giữ lại để tham khảo.


def generate_values(n: int, seed: int = 42) -> list[tuple[str, str]]:
    """Sinh tối đa n cặp (nhóm, giá trị) không trùng, chia đều theo nhóm.

    Nhóm nào có ít tổ hợp (ví dụ văn bản tự do) thì dừng khi hết giá trị mới,
    nên tổng có thể nhỏ hơn n. Số thật ghi trong manifest.json.
    """
    r = random.Random(seed)
    quota = max(1, n // len(CATEGORIES))
    out, all_seen = [], set()
    for cat, make in CATEGORIES.items():
        got, misses = 0, 0
        while got < quota and misses < 2000:
            v = make(r)
            if v in all_seen:  # không trùng trong nhóm lẫn giữa các nhóm
                misses += 1
                continue
            all_seen.add(v)
            got += 1
            out.append((cat, v))
    return out


def load(n: int = 4000, seed: int = 42) -> list[Sample]:
    out = []
    for cat, v in generate_values(n, seed):
        fields = parse_raw(embed(v))
        s = Sample(source="hardneg", label=BENIGN, label_tier="auto", attack_family=f"hardneg:{cat}", **fields)
        s.validate()
        out.append(s)
    return out
