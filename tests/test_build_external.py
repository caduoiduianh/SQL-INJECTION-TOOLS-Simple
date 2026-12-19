"""Kiểm thử build_external đọc đệ quy thư mục con và file không đuôi."""
from sqli.data import build_external


def test_build_external_recursive_and_extensionless(tmp_path):
    p_dir = tmp_path / "payloads"
    (p_dir / "seclists").mkdir(parents=True)
    (p_dir / "payloadsallthethings").mkdir(parents=True)

    (p_dir / "seclists" / "Generic-SQLi.txt").write_text(
        "# comment\n' OR 1=1--\n' UNION SELECT 1,2--\n", encoding="utf-8"
    )
    (p_dir / "seclists" / "NoSQL.txt").write_text('{"$ne": 1}\n', encoding="utf-8")
    (p_dir / "seclists" / "README.md").write_text("# SecLists\n", encoding="utf-8")
    (p_dir / "payloadsallthethings" / "SQL-Injection").write_text(
        "1' AND SLEEP(5)#\n' OR 1=1--\n", encoding="utf-8"
    )
    (p_dir / "payloadsallthethings" / "LICENSE").write_text("MIT License\n", encoding="utf-8")

    out_csv = tmp_path / "out" / "test_external.csv"
    df = build_external(p_dir, out_csv)

    assert out_csv.exists()
    assert len(df) == 3  # 4 dòng hợp lệ trừ 1 dòng trùng "' OR 1=1--"
    assert set(df["label"]) == {1}
    assert set(df["source"]) == {"payload:Generic-SQLi", "payload:SQL-Injection"}
