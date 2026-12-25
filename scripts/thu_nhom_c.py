"""Thử nhóm đặc trưng C (loại từ) và bổ sung mẫu học cho #9. KHÔNG chấm test, external.

    python scripts/thu_nhom_c.py                      # 4 phương án: validation + nửa stress "để xem"
    python scripts/thu_nhom_c.py --chot "ABC+bs"      # chấm MỘT LẦN bản đã chọn và bản gốc AB trên nửa để dành

Bộ stress chia đôi theo payload gốc (nhãn 1) hoặc theo mẫu câu (nhãn 0), nên một payload không nằm ở cả hai nửa.
Mỗi phương án xong là lưu mô hình và ghi CSV; dừng giữa chừng thì chạy lại lệnh cũ để làm tiếp.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import time
import zlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sqli.bo_sung import tao_bo_sung
from sqli.data import read_jsonl_frame
from sqli.evaluate import metrics_at, threshold_by_source
from sqli.preprocess import prepare
from sqli.train import build_pipeline

PHUONG_AN = {"AB": ("AB", False), "ABC": ("ABC", False), "AB+bs": ("AB", True), "ABC+bs": ("ABC", True)}


def _gon(raw: str) -> str:
    return re.sub(r"\s+", "", prepare(raw).n2)


def doc_stress(path: str, external: str) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df["label"] = df["label"].astype(int)
    df["vi_tri"] = df["bien_the"].str.extract(r"vi_tri=(\w+)", expand=False)
    ext = pd.read_csv(external, dtype=str, keep_default_na=False)
    goc = sorted({_gon(r).split("q=", 1)[-1] for r in ext.loc[ext["label"] == "1", "request"]}, key=len, reverse=True)
    goc = [g for g in goc if len(g) >= 4]
    khoa = []
    for raw, label in zip(df["request"], df["label"]):
        g = _gon(raw)
        k = next((p for p in goc if p in g), None) if label == 1 else None
        khoa.append(k or re.sub(r"[\d]+", "0", g.split("|")[0]))
    df["khoa"] = khoa
    df["khop"] = pd.Series(khoa).isin(goc).to_numpy()
    df["de_danh"] = [zlib.crc32(k.encode()) % 2 == 1 for k in khoa]
    return df


def do_stress(df: pd.DataFrame, s: np.ndarray, thr: float) -> dict:
    canh_bao = pd.Series(s >= thr, index=df.index)
    tc = df["label"] == 1
    bt = (df["label"] == 0) & (df["nhom"] != "ma_sql_hop_le")
    ra = {"stress_recall": canh_bao[tc].mean(), "stress_fpr": canh_bao[bt].mean(),
          "recall_tai_fpr2": (s[tc.to_numpy()] > np.quantile(s[bt.to_numpy()], 0.98)).mean()}
    ra |= {f"recall_{v}": canh_bao[tc & (df["vi_tri"] == v)].mean() for v in ("cookie", "json", "form", "get", "path")}
    ra |= {f"nham_{n}": canh_bao[(df["label"] == 0) & (df["nhom"] == n)].mean()
           for n in ("ky_hieu", "ten_dau_nhay", "tu_khoa_sql", "ma_sql_hop_le")}
    return ra


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="data/processed")
    ap.add_argument("--stress", default="data/stress/bo_100k_v2.csv")
    ap.add_argument("--external", default="data/external/test_external.csv", help="chỉ để lấy danh sách payload gốc")
    ap.add_argument("--models", default="models")
    ap.add_argument("--out", default="results")
    ap.add_argument("--chot", choices=[k for k in PHUONG_AN if k != "AB"])
    ap.add_argument("--mau", type=int, help="chỉ dùng N mẫu train (thử nhanh)")
    a = ap.parse_args()
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    if subprocess.run(["git", "status", "--porcelain", "--", "src"], capture_output=True, text=True).stdout.strip():
        raise SystemExit("src/ có thay đổi chưa commit, số liệu sẽ không khớp mã commit.")
    file_mo_hinh = {k: Path(a.models) / f"thu_{k.replace('+', '_')}_{commit}.joblib" for k in PHUONG_AN}
    print("Đang chia bộ stress theo payload gốc...", flush=True)
    st = doc_stress(a.stress, a.external)
    print(f"  {len(st)} request, {st.loc[st.label == 1, 'khop'].mean():.1%} mẫu tấn công khớp được payload gốc; "
          f"để dành {st.de_danh.mean():.1%}", flush=True)

    if a.chot:
        out = Path(a.out) / f"thu_nhom_c_chot_{commit}.csv"
        if out.exists():
            raise SystemExit(f"{out} đã có: nửa để dành chỉ chấm một lần.")
        nua = st[st.de_danh]
        rows = []
        for ten in ("AB", a.chot):
            obj = joblib.load(file_mo_hinh[ten])
            rows.append({"phuong_an": ten, "threshold": obj["threshold"],
                         **do_stress(nua, obj["pipeline"].predict_proba(nua["request"])[:, 1], obj["threshold"])})
        bang = pd.DataFrame(rows)
        bang.to_csv(out, index=False)
        print("\nNửa stress để dành:\n" + bang.set_index("phuong_an").T.round(4).to_string())
        print(f"\nĐã ghi {out}")
        return

    out = Path(a.out) / f"thu_nhom_c_{commit}.csv"
    xong = pd.read_csv(out) if out.exists() else pd.DataFrame()
    data, nua = Path(a.data), st[~st.de_danh]
    tr, va = read_jsonl_frame(data / "train.jsonl"), read_jsonl_frame(data / "val.jsonl")
    if a.mau:
        tr = tr.sample(a.mau, random_state=1)
    bs = tao_bo_sung(data / "train.jsonl", n_moi_nhan=6000 if not a.mau else max(a.mau // 13, 50))
    for i, (ten, (mode, them)) in enumerate(PHUONG_AN.items(), 1):
        if len(xong) and ten in set(xong["phuong_an"]) and file_mo_hinh[ten].exists():
            print(f"[{i}/4] {ten}: đã có, bỏ qua", flush=True)
            continue
        print(f"[{i}/4] {ten}: đang huấn luyện...", flush=True)
        t0 = time.time()
        d = pd.concat([tr, bs], ignore_index=True) if them else tr
        pipe = build_pipeline("xgb", mode, d["label"].to_numpy(), tfidf="compact")
        pipe.fit(d["request"], d["label"])
        s = pipe.predict_proba(va["request"])[:, 1]
        thr = threshold_by_source(va["label"], s, va["source"], 0.02)
        v = metrics_at(va["label"], s, thr)
        row = {"phuong_an": ten, "threshold": thr, "val_recall": v["recall"], "val_fpr": v["fpr"], "val_fp": v["fp"],
               "val_fn": v["fn"], **do_stress(nua, pipe.predict_proba(nua["request"])[:, 1], thr),
               "giay": round(time.time() - t0), "commit": commit}
        joblib.dump({"pipeline": pipe, "threshold": thr, "meta": {"name": f"XGBoost ({ten}) thử", "features": mode}},
                    file_mo_hinh[ten])
        xong = pd.concat([xong, pd.DataFrame([row])], ignore_index=True)
        xong.to_csv(out, index=False)
        print(f"    {row['giay']}s: val recall {v['recall']:.4f} FPR {v['fpr']:.4%} | "
              f"stress recall {row['stress_recall']:.4f} FPR {row['stress_fpr']:.4%}", flush=True)
    print("\n" + xong.drop(columns=["commit"]).set_index("phuong_an").T.round(4).to_string())
    print(f"\nĐã ghi {out}. Nửa để dành CHƯA chấm.")


if __name__ == "__main__":
    main()
