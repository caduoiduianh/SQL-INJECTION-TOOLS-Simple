"""Vẽ biểu đồ và bảng so sánh mô hình (#11) từ các file compare_val_*.csv. Không huấn luyện, không đọc test.

    python scripts/ve_so_sanh.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "results"
NGUON = ["compare_val_A_B_AB_e50918d.csv", "compare_val_ABC_b66b79d.csv", "compare_val_ABC_seed1234_b66b79d.csv"]
SO_BINH_THUONG, SO_SQLI = 15016, 10877  # validation đóng băng a118d4d7
TEN = {"logreg": "LogReg", "linsvm": "LinearSVM", "rf": "Random Forest", "xgb": "XGBoost"}
NHOM = {"A": "A", "B": "B", "AB": "AB", "ABC": "ABC + bổ sung"}
CHON, KHAC, CHU, MO, NEN = "#257de0", "#b9b8b2", "#191919", "#666666", "#ffffff"


def doc() -> pd.DataFrame:
    d = pd.concat([pd.read_csv(RESULTS / f) for f in NGUON], ignore_index=True)
    if set(d["split"]) != {"val"}:
        raise ValueError("Chỉ được dùng kết quả validation")
    d = d[d["seed"].notna()].copy()
    so = d.groupby(["features", "model"])["seed"].agg(["count", "nunique"])
    if len(so) != 16 or not (so == 5).all().all():
        raise ValueError("Cần đủ 16 cấu hình, mỗi cấu hình 5 seed khác nhau")
    d["fp"] = (d["fpr"] * SO_BINH_THUONG).round().astype(int)
    d["fn"] = ((1 - d["recall"]) * SO_SQLI).round().astype(int)
    return d


def so_vn(x: float, le: int = 2) -> str:
    return f"{x:.{le}f}".replace(".", ",")


def ve(d: pd.DataFrame, cot: str, thu_tu: dict, chon: str, tieu_de: str, ghi_chu: str, ra: Path) -> None:
    fig, truc = plt.subplots(1, 2, figsize=(9.6, 3.5), sharey=True, facecolor=NEN)
    for ax, (chi_so, ten) in zip(truc, [("fp", f"Báo nhầm (trên {SO_BINH_THUONG:,} request bình thường)"),
                                        ("fn", f"Bỏ sót (trên {SO_SQLI:,} request SQLi)")]):
        g = d.groupby(cot)[chi_so].agg(["mean", "min", "max"]).loc[list(thu_tu)]
        y = range(len(g))
        ax.set_facecolor(NEN)
        ax.barh(y, g["mean"], height=0.5, color=[CHON if k == chon else KHAC for k in g.index])
        ax.hlines(y, g["min"], g["max"], color=MO, linewidth=1.2)
        rong = g["max"].max()
        for i, (_, r) in enumerate(g.iterrows()):
            ax.text(r["max"] + rong * 0.025, i, so_vn(r["mean"], 0 if r["min"] == r["max"] else 1),
                    va="center", color=CHU, fontsize=11)
        ax.set_xlim(0, rong * 1.16)
        ax.set_title(ten.replace(",", "."), loc="left", fontsize=10.5, color=MO)
        ax.set_yticks(list(y), [thu_tu[k] for k in g.index], fontsize=11, color=CHU)
        ax.tick_params(length=0)
        ax.set_xticks([])
        for canh in ax.spines.values():
            canh.set_visible(False)
        ax.spines["left"].set_visible(True)
        ax.spines["left"].set_color("#c3c2b7")
    truc[0].invert_yaxis()
    fig.suptitle(tieu_de, x=0.012, ha="left", fontsize=13.5, fontweight="bold", color=CHU)
    fig.text(0.012, 0.02, ghi_chu, fontsize=9, color=MO)
    fig.tight_layout(rect=(0, 0.07, 1, 0.97), w_pad=2.5)
    fig.savefig(ra, dpi=200, facecolor=NEN)
    plt.close(fig)


def bang(d: pd.DataFrame) -> str:
    dong = ["| Đặc trưng | Mô hình | Báo nhầm (TB) | Bỏ sót (TB) | FPR | Recall | F1 |", "|---|---|---:|---:|---:|---:|---:|"]
    for n in NHOM:
        for m in TEN:
            x = d[(d["features"] == n) & (d["model"] == m)]
            pt = [f"{so_vn(x[c].mean() * 100)}% ± {so_vn(x[c].std() * 100)}" for c in ("fpr", "recall", "f1")]
            dong.append(f"| {NHOM[n]} | {TEN[m]} | {so_vn(x['fp'].mean(), 1)} | {so_vn(x['fn'].mean(), 1)} | "
                        + " | ".join(pt) + " |")
    return "\n".join(dong)


def main() -> None:
    d = doc()
    chung = "Thấp hơn là tốt hơn. Validation, trung bình 5 seed, vạch ngang là khoảng thấp nhất đến cao nhất."
    ve(d[d["features"] == "ABC"], "model", TEN, "xgb", "XGBoost bỏ sót ít như LinearSVM nhưng báo nhầm ít hơn",
       chung + " Đặc trưng ABC + mẫu bổ sung.", RESULTS / "bieu_do_mo_hinh_e50918d.png")
    ve(d[d["model"] == "xgb"], "features", NHOM, "ABC", "Kết hợp các nhóm đặc trưng giúp XGBoost bỏ sót ít hơn",
       chung + " Mô hình XGBoost.", RESULTS / "bieu_do_dac_trung_e50918d.png")
    print(bang(d))


if __name__ == "__main__":
    main()
