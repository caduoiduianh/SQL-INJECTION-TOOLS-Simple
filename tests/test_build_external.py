"""Kiểm thử build_external đọc đệ quy, lọc SQLi và ghép nhãn 0 từ thư mục benign."""
import pandas as pd

from sqli.data import build_external


def _make_payload_dir(base):
    p_dir = base / "payloads"
    (p_dir / "seclists").mkdir(parents=True)
    (p_dir / "payloadsallthethings").mkdir(parents=True)

    (p_dir / "seclists" / "Generic-SQLi.txt").write_text(
        "# comment\n' OR 1=1--\n' UNION SELECT 1,2--\n21 %\n", encoding="utf-8"
    )
    (p_dir / "seclists" / "NoSQL.txt").write_text('{"$ne": 1}\n', encoding="utf-8")
    (p_dir / "seclists" / "README.md").write_text("# SecLists\n", encoding="utf-8")
    (p_dir / "payloadsallthethings" / "SQL-Injection").write_text(
        "1' AND SLEEP(5)#\n' OR 1=1--\n", encoding="utf-8"
    )
    (p_dir / "payloadsallthethings" / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    return p_dir


def test_build_external_without_benign_warns(tmp_path, capsys):
    p_dir = _make_payload_dir(tmp_path)
    out_csv = tmp_path / "out" / "test_external.csv"
    df = build_external(p_dir, out_csv, benign_dir=tmp_path / "missing_benign")

    captured = capsys.readouterr().out
    assert "CẢNH BÁO" in captured
    assert out_csv.exists()
    assert len(df) == 3
    assert set(df["label"]) == {1}
    assert set(df["source"]) == {"payload:Generic-SQLi", "payload:SQL-Injection"}


def test_build_external_with_benign_balances_and_dedupes_train(tmp_path, capsys):
    p_dir = _make_payload_dir(tmp_path)
    b_dir = tmp_path / "benign" / "seclists"
    b_dir.mkdir(parents=True)
    # Gồm cả từ thường, chuỗi trùng với train, và chuỗi khớp has_sql_syntax ("select", "or") nhưng nhãn 0 vẫn phải giữ
    (b_dir / "names.txt").write_text("# header\nalice\nbob\ncharlie\nselect\n", encoding="utf-8")
    (b_dir / "params.txt").write_text("page\nlimit\nuser_in_train\n", encoding="utf-8")

    out_dir = tmp_path / "proc"
    out_dir.mkdir()
    pd.DataFrame(
        {
            "request": ["GET /search?q=user_in_train HTTP/1.1"],
            "label": [0],
            "source": ["csic2010"],
            "attack_family": [""],
        }
    ).to_csv(out_dir / "train.csv", index=False)

    out_csv = out_dir / "test_external_v2.csv"
    df = build_external(p_dir, out_csv, benign_dir=tmp_path / "benign", seed=42)

    out_log = capsys.readouterr().out
    assert "khớp has_sql_syntax" in out_log
    assert "đã bỏ 1 dòng trùng với train/val/test" in out_log
    assert len(df[df["label"] == 1]) == 3
    assert len(df[df["label"] == 0]) == 3
    assert all(r.startswith("GET /search?q=") and r.endswith(" HTTP/1.1") for r in df["request"])
    assert "GET /search?q=user_in_train HTTP/1.1" not in set(df["request"])
    assert set(df[df["label"] == 0]["source"]) == {"benign:names", "benign:params"}
