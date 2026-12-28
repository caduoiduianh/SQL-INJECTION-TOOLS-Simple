"""Tập vàng gán tay (issue #7): lấy mẫu, gán nhãn bằng một phím, so hai người, chốt nhãn.

    python scripts/tap_vang.py gan --nguoi long            # người 1: gán đủ 300 mẫu
    python scripts/tap_vang.py gan --nguoi duyanh --cheo   # người 2: gán độc lập 100 mẫu chung
    python scripts/tap_vang.py soat --nguoi long           # gán lại độc lập các dạng dễ nhầm
    python scripts/tap_vang.py so   --a long --b duyanh    # mức đồng thuận, Cohen's kappa
    python scripts/tap_vang.py chot --a long --b duyanh    # hai người cùng xem ca lệch, chốt nhãn cuối

Mẫu lấy từ tập test, tất định theo seed: máy nào có đúng test.jsonl cũng ra cùng 300 mẫu.
Khi gán KHÔNG hiện nguồn, nhãn gốc, nhóm hay điểm mô hình. File trong results/ chỉ có mã mẫu và nhãn.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import random
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote_plus

from sqlidata.schema import BENIGN, read_jsonl

TEST_SHA = "0528cda9"
SEED, MOI_NHOM = 2026, 100
PHIM = {"1": "sqli", "2": "tan_cong_khac", "3": "binh_thuong", "4": "khong_ro"}
COT = ["stt", "id", "nhan", "ghi_chu"]
TRAN_NGUON = 50  # mỗi nguồn không quá một nửa của một nhóm

_LAM_ROI = re.compile(
    r"%25[0-9a-f]{2}|/\*.*?\*/|\bcha?r\s*\(|\b0x[0-9a-f]{4,}|\w\)?\|\|\(?\w|\bconcat|%0[9ad]|\bunhex|\bascii\s*\(", re.I | re.S)
# Ca biên: giá trị ngắn, chỉ có một hai dấu hiệu (dò tìm, câu dở dang).
_CA_BIEN = re.compile(
    r"['\"`]|\border\s+by\s+\d+|\bgroup\s+by\s+\d+|\bhaving\b|\b(?:or|and)\b\s*\S*\s*[=<>]|--\s*$|#\s*$|;\s*$", re.I)
_BT_KHO = re.compile(
    r"['\"`;#]|--|\b(?:select|union|or|and|drop|insert|update|delete|where|order|from|table|sleep|having|join|null)\b", re.I)
_PATH_KHO = re.compile(r"['\"`;#|]|--|<|\{\{")
_COOKIE_PHIEN = re.compile(r"^(?:comment_author\w*=x|wordpress_\w+=[\w|%. +-]*|wp-settings[\w-]*=[\w%&=. -]*)$", re.I)

# Các dạng hay gán lệch quy tắc. Chọn theo chữ trong request, không theo nhãn gốc hay nhãn đã gán,
# nên mẫu gán đúng cũng được hỏi lại và người gán không biết mẫu nào đang lệch.
_DE_NHAM = re.compile(
    r"INJECTED_PARAM|\(\)\s*\{ *:|\bsleep\b|\bwaitfor\b|\bbenchmark\b"
    r"|\b(?:group|order)\s+by\s+\d|\biif\s*\(|\b(?:delete|insert|drop)\s+(?:from|into|table)\b"
    r"|^\S+ /[^?\n]*['\"]|=[^&\n]{0,12}\\?['\"](?:&|$)"
    r"|=[^&\n=]{0,25}\b(?:or|and)\b\s*['\"(]*\w+['\"]*\s*=\s*['\"]?\w+['\"]?(?:&|$)", re.I | re.M)


def giai_ma(text: str, lop: int = 4) -> str:
    for _ in range(lop):
        moi = unquote_plus(text)
        if moi == text:
            break
        text = moi
    return text


def _gia_tri(s) -> list[str]:
    try:
        return [giai_ma(v) for loc, name, v in s.ml_parameters() if not _COOKIE_PHIEN.match(f"{name}={v}")]
    except (ValueError, TypeError):
        return []


def nhom_mau(s) -> str | None:
    """Xếp mẫu vào nhóm để bốc đủ ca khó. Chỉ nhìn chữ trong request, không dùng mô hình hay luật baseline."""
    gt, path = _gia_tri(s), giai_ma(s.path)
    if s.label == BENIGN:
        return "binh_thuong_kho" if any(_BT_KHO.search(v) for v in gt) or _PATH_KHO.search(path) else None
    if any(len(v) <= 30 and _CA_BIEN.search(v) for v in gt):
        return "ca_bien"
    if _LAM_ROI.search(s.path) or any(_LAM_ROI.search(v) for v in [*gt, s.body, *(v for _, v in s.query)]):
        return "lam_roi"
    return "ca_bien" if s.source == "srbh2020" and _CA_BIEN.search(path) and len(path) <= 60 else None


def lay_mau(path: Path) -> list:
    r = random.Random(SEED)
    nhom: dict[str, dict[str, list]] = {}
    for s in sorted(read_jsonl(str(path)), key=lambda s: s.id):
        if n := nhom_mau(s):
            nhom.setdefault(n, {}).setdefault(s.source, []).append(s)
    chon, da_co = [], set()
    for ten in ("ca_bien", "lam_roi", "binh_thuong_kho"):
        ds = nhom.get(ten, {})
        for v in ds.values():
            r.shuffle(v)
        dem, lay = Counter(), 0
        while lay < MOI_NHOM and any(ds.values()):
            for nguon in sorted(ds):  # lần lượt từng nguồn, mỗi cụm tối đa một mẫu
                while ds[nguon] and lay < MOI_NHOM and dem[nguon] < TRAN_NGUON:
                    s = ds[nguon].pop()
                    if s.group_id not in da_co:
                        da_co.add(s.group_id)
                        chon.append((ten, s))
                        dem[nguon] += 1
                        lay += 1
                        break
                if dem[nguon] >= TRAN_NGUON:
                    ds[nguon] = []
        if lay < MOI_NHOM:
            print(f"Lưu ý: nhóm {ten} chỉ lấy được {lay}/{MOI_NHOM} mẫu")
    r.shuffle(chon)
    return chon


def bo_cheo(mau: list) -> list[int]:
    """Số thứ tự các mẫu gán chéo: khoảng 1/3 mỗi nhóm."""
    dem, ra = Counter(), []
    for i, (ten, _) in enumerate(mau, 1):
        if dem[ten] % 3 == 0:
            ra.append(i)
        dem[ten] += 1
    return ra[:MOI_NHOM]


def bo_soat(mau: list) -> list[int]:
    return [i for i, (_, s) in enumerate(mau, 1)
            if _DE_NHAM.search(hien_request(s).split("\n\n--- bản gốc")[0])]


def _sach(t: str) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "?", t)


def hien_request(s) -> str:
    dong = [f"{s.method} {s.path}" + ("?" + "&".join(f"{k}={v}" for k, v in s.query) if s.query else "")]
    ck = [f"{k}={v}" for k, v in s.cookies.items()]
    hien = [c for c in ck if not _COOKIE_PHIEN.match(c)]
    if hien:
        dong.append("Cookie: " + "; ".join(hien))
    if len(ck) > len(hien):
        dong.append(f"(ẩn {len(ck) - len(hien)} cookie phiên không có gì lạ)")
    if s.body:
        dong.append("Body: " + s.body)
    goc = "\n".join(dong)
    gm = giai_ma(goc)
    ra = _sach(gm)[:3000]
    return ra if gm == goc else f"{ra}\n\n--- bản gốc chưa giải mã ---\n{_sach(goc)[:1500]}"


def doc_nhan(p: Path) -> dict[int, dict]:
    if not p.exists():
        return {}
    with open(p, encoding="utf-8", newline="") as f:
        return {int(r["stt"]): r for r in csv.DictReader(f)}


def ghi_nhan(p: Path, ds: dict[int, dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_suffix(".tmp")
    with open(tam, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COT)
        w.writeheader()
        w.writerows(ds[k] for k in sorted(ds))
    os.replace(tam, p)


def phim() -> str:
    try:
        import msvcrt
        return msvcrt.getwch().lower()
    except ImportError:
        import termios
        import tty
        fd = sys.stdin.fileno()
        cu = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            return sys.stdin.read(1).lower()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, cu)


def vong_gan(mau, viec: list[int], p: Path, ds: dict, tieu_de=lambda i: "") -> None:
    k = next((k for k, i in enumerate(viec) if i not in ds), len(viec))
    while k < len(viec):
        i = viec[k]
        s = mau[i - 1][1]
        cu = ds.get(i, {})
        print(f"\033[2J\033[H[{k + 1}/{len(viec)}]  mẫu số {i}   đã gán {sum(j in ds for j in viec)}/{len(viec)}   "
              f"nhãn hiện tại: {cu.get('nhan') or '-'}{' | ' + cu['ghi_chu'] if cu.get('ghi_chu') else ''}{tieu_de(i)}\n")
        print(hien_request(s))
        print("\n1 = SQLi   2 = tấn công khác   3 = bình thường   4 = không rõ   "
              "g = ghi chú   b = quay lại   q = thoát", flush=True)
        c = phim()
        if c in PHIM:
            moi = i not in ds
            ds[i] = {"stt": i, "id": s.id, "nhan": PHIM[c], "ghi_chu": cu.get("ghi_chu", "")}
            ghi_nhan(p, ds)
            k += 1
            while moi and k < len(viec) and viec[k] in ds:  # không bắt bấm lại mẫu đã gán
                k += 1
        elif c == "g":
            if i in ds:
                ds[i]["ghi_chu"] = input("Ghi chú: ").strip()
                ghi_nhan(p, ds)
            else:
                input("Gán nhãn trước, rồi bấm b quay lại để ghi chú. Enter để tiếp tục.")
        elif c == "b":
            k = max(k - 1, 0)
        elif c in ("q", ""):
            break
    xong = sum(j in ds for j in viec)
    print(f"\nĐã gán {xong}/{len(viec)}. Lưu ở {p}")


def soat(mau, p: Path) -> None:
    """Gán lại từ đầu các dạng dễ nhầm, không hiện nhãn cũ. Đủ hết mới thay vào file chính, bản cũ được giữ."""
    chinh = doc_nhan(p)
    viec = [i for i in bo_soat(mau) if i in chinh]
    if not viec:
        raise SystemExit(f"{p} chưa có mẫu nào cần soát")
    tam, cu = p.with_name(f"{p.stem}_soat.csv"), p.with_name(f"{p.stem}_truoc_soat.csv")
    if cu.exists():
        raise SystemExit(f"Đã soát một lần rồi ({cu}), không soát lại")
    ds = doc_nhan(tam)
    vong_gan(mau, viec, tam, ds)
    if any(i not in ds for i in viec):
        print("Chưa xong. File chính giữ nguyên, chạy lại lệnh này để làm tiếp.")
        return
    shutil.copy2(p, cu)
    doi = sum(chinh[i]["nhan"] != ds[i]["nhan"] for i in viec)
    ghi_nhan(p, chinh | {i: ds[i] for i in viec})
    print(f"Đã soát {len(viec)} mẫu, đổi {doi}. Bản trước khi soát: {cu}")


def kappa(a: list, b: list) -> float:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in ca) / n**2
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def nhi_phan(nhan: str) -> str:
    return "sqli" if nhan == "sqli" else "khong_phai_sqli"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lenh", choices=["gan", "soat", "so", "chot"])
    ap.add_argument("--nguoi")
    ap.add_argument("--cheo", action="store_true", help="chỉ gán 100 mẫu chung")
    ap.add_argument("--a")
    ap.add_argument("--b")
    ap.add_argument("--test", default="data/processed/test.jsonl")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    path = Path(a.test)
    if not path.exists():
        raise SystemExit(f"Chưa có {path}. Chạy: xz -dk data/processed/test.jsonl.xz")
    if not hashlib.sha256(path.read_bytes()).hexdigest().startswith(TEST_SHA):
        raise SystemExit(f"{path} không phải bản đã đóng băng ({TEST_SHA}...). Chạy: git pull, rồi xz -dkf data/processed/test.jsonl.xz")
    file = lambda ten: Path(a.out) / f"tap_vang_{ten}.csv"  # noqa: E731
    mau = lay_mau(path)

    if a.lenh in ("gan", "soat"):
        if not a.nguoi or not re.fullmatch(r"[a-z0-9]+", a.nguoi) or a.nguoi == "chot":
            raise SystemExit("Cần --nguoi <tên>, chữ thường không dấu, ví dụ: --nguoi long")
        if a.lenh == "soat":
            soat(mau, file(a.nguoi))
            return
        viec = bo_cheo(mau) if a.cheo else list(range(1, len(mau) + 1))
        vong_gan(mau, viec, file(a.nguoi), doc_nhan(file(a.nguoi)))
        return

    if not (a.a and a.b):
        raise SystemExit("Cần --a và --b")
    na, nb = doc_nhan(file(a.a)), doc_nhan(file(a.b))
    chung = [i for i in bo_cheo(mau) if i in na and i in nb]
    if not chung:
        raise SystemExit("Hai người chưa có mẫu chung nào")
    sai = [i for i in range(1, len(mau) + 1) for n in (na, nb) if i in n and n[i]["id"] != mau[i - 1][1].id]
    if sai:
        raise SystemExit(f"Mã mẫu không khớp ở {len(sai)} dòng, hai máy đang dùng bản khác nhau")
    la, lb = [na[i]["nhan"] for i in chung], [nb[i]["nhan"] for i in chung]
    lech = [i for i in chung if na[i]["nhan"] != nb[i]["nhan"]]
    pa, pb = [nhi_phan(x) for x in la], [nhi_phan(x) for x in lb]
    print(f"Mẫu chung: {len(chung)}/{len(bo_cheo(mau))}")
    print(f"SQLi hay không phải SQLi: đồng thuận {sum(x == y for x, y in zip(pa, pb)) / len(chung):.1%}, kappa {kappa(pa, pb):.3f}")
    print(f"Đủ 4 nhãn:                đồng thuận {1 - len(lech) / len(chung):.1%}, kappa {kappa(la, lb):.3f}")
    print(f"Lệch {len(lech)} mẫu: {lech}")
    if a.lenh == "so":
        return

    if len(na) < len(mau):
        raise SystemExit(f"{a.a} mới gán {len(na)}/{len(mau)} mẫu, chưa chốt được")
    can_xem = sorted(set(lech) | {i for i, r in na.items() if r["nhan"] == "khong_ro"})
    chot = doc_nhan(file("chot")) or {i: dict(r) for i, r in na.items() if i not in can_xem}
    input(f"Cần hai người cùng xem {len(can_xem)} mẫu. Enter để bắt đầu.")
    vong_gan(mau, can_xem, file("chot"), chot,
             lambda i: f"\n{a.a}: {na[i]['nhan']}" + (f" | {a.b}: {nb[i]['nhan']}" if i in nb else ""))
    if len(chot) == len(mau):
        print("Nhãn cuối:", dict(Counter(r["nhan"] for r in chot.values())), "| 'khong_ro' không dùng để chấm")


if __name__ == "__main__":
    main()
