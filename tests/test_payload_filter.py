"""Kiểm thử bộ lọc cú pháp SQL cho danh sách payload công khai."""
import pytest

from sqli.data import filter_payload_dir, has_sql_syntax

KEPT_EXAMPLES = [
    "1' OR 1=1--",
    "' UNION SELECT username, password FROM users--",
    "1; DROP TABLE users--",
    "admin\"--",
    "`id`=1 OR 1=1",
    "1 AND SLEEP(5)#",
    "1' WAITFOR DELAY '0:0:5'--",
    "1' ORDER BY 10--",
    "1%27%20UN/**/ION%20SEL/**/ECT%201--",
    "0x77616974666f722064656c6179",
]

DROPPED_EXAMPLES = [
    "21 %",
    "+sqlvuln",
    "sqlvuln",
    "(sqlattempt2)",
    "12345",
    "hello world",
    "asc",
    "limit",
    "3.10E+17",
    "//",
]


@pytest.mark.parametrize("payload", KEPT_EXAMPLES)
def test_has_sql_syntax_keeps_valid_sqli(payload):
    assert has_sql_syntax(payload) is True


@pytest.mark.parametrize("payload", DROPPED_EXAMPLES)
def test_has_sql_syntax_drops_non_sql(payload):
    assert has_sql_syntax(payload) is False


def test_filter_payload_dir_counts(tmp_path):
    (tmp_path / "a.txt").write_text("\n".join(KEPT_EXAMPLES[:5] + DROPPED_EXAMPLES[:5]), encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "blind_no_ext").write_text(
        "# comment line should be ignored\n" + "\n".join(KEPT_EXAMPLES[5:] + DROPPED_EXAMPLES[5:]),
        encoding="utf-8",
    )
    (tmp_path / "NoSQL.txt").write_text('{"$ne": 1}\n', encoding="utf-8")
    (tmp_path / "LICENSE").write_text("MIT License\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# readme\n", encoding="utf-8")

    res = filter_payload_dir(tmp_path)
    assert res["total_raw"] == 20
    assert len(res["kept"]) == 10
    assert len(res["dropped"]) == 10
    assert res["by_file"]["a.txt"] == {"total": 10, "kept": 5, "dropped": 5}
    assert res["by_file"]["sub/blind_no_ext"] == {"total": 10, "kept": 5, "dropped": 5}


def test_filter_payload_dir_skips_hash_comments(tmp_path):
    (tmp_path / "c.txt").write_text("# header comment\n  # indented comment\n' OR 1=1--\n21 %\n", encoding="utf-8")
    res = filter_payload_dir(tmp_path)
    assert res["total_raw"] == 2
    assert [p for p, _ in res["kept"]] == ["' OR 1=1--"]
    assert [p for p, _ in res["dropped"]] == ["21 %"]
