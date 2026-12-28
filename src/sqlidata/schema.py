"""Schema chung cho mọi nguồn dữ liệu (R1).

Mọi adapter phải trả về Sample. Đây là hợp đồng giữa R1 (dữ liệu) và R2/R3/R4:
đổi schema sau khi đóng băng v1 = làm lại toàn bộ khối dữ liệu.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

SCHEMA_VERSION = "1.0"

# label: 0 = bình thường, 1 = có dấu hiệu SQLi.
# Tấn công KHÔNG phải SQLi (xss, cmdi, path-traversal...) -> label = -1 (OTHER_ATTACK):
# không vào train/test chính, giữ riêng để phân tích false positive về sau.
BENIGN, SQLI, OTHER_ATTACK = 0, 1, -1

# Cookie phiên là chuỗi ngẫu nhiên do server cấp, không phải đầu vào người dùng:
# để chúng trong values() thì mọi request đều "khác nhau" và dedup/đặc trưng bị nhiễu.
SESSION_COOKIE = re.compile(
    r"^(jsessionid|phpsessid|asp\.net_sessionid|sessionid|sid|csrftoken|_ga.*|wordpress_.*|wp-settings.*)$", re.I)

SOURCES = {"csic2010", "srbh2020", "httpparams", "lab_sqlmap", "lab_benign", "hardneg", "sqli_aug"}
LABEL_TIERS = {"auto", "heuristic", "gold"}  # heuristic = nhãn suy từ regex, chưa kiểm chứng


@dataclass
class Sample:
    source: str                      # một trong SOURCES
    label: int                       # BENIGN / SQLI / OTHER_ATTACK
    method: str                      # GET, POST, ...
    path: str
    query: list                      # [[name, value], ...] giữ thứ tự, giữ tham số trùng tên
    body: str
    content_type: str
    headers: dict                    # chỉ các header được chọn (đã chuẩn hóa tên về chữ thường)
    cookies: dict
    raw: str                         # request thô; giữ nguyên kiểu xuống dòng
    label_tier: str = "auto"         # auto = theo nhãn nguồn; heuristic = suy bằng regex; gold = gán tay độc lập
    attack_family: str = ""          # nhãn gốc của nguồn (sqli / xss / norm / CAPEC...), để truy vết
    timestamp: Optional[str] = None
    id: str = ""                     # sha1(raw) - điền tự động
    group_id: Optional[str] = None   # điền ở bước dedup/cluster
    split: Optional[str] = None      # train/val/test - điền ở bước split
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self):
        if not self.id:
            self.id = hashlib.sha1(self.raw.encode("utf-8", "surrogatepass")).hexdigest()

    def validate(self, *, processed: bool = False, body_encoding: str | None = None) -> None:
        """Validate without assert (also enforced under python -O).

        processed=True additionally requires a group and an assigned split.
        Content-Length is NOT silently repaired: raw is the source of truth.
        Its original byte encoding cannot be inferred from this string schema.
        """
        def require(ok, message):
            if not ok:
                raise ValueError(message)
        require(isinstance(self.source, str) and self.source in SOURCES, "invalid source")
        require(type(self.label) is int and self.label in (BENIGN, SQLI, OTHER_ATTACK), "invalid label")
        require(isinstance(self.label_tier, str) and self.label_tier in LABEL_TIERS, "invalid label_tier")
        require(self.schema_version == SCHEMA_VERSION, "unsupported schema_version")
        for name in ("method", "path", "body", "content_type", "raw", "attack_family", "id"):
            require(isinstance(getattr(self, name), str), f"{name} must be str")
        require(bool(re.fullmatch(r"[A-Z]+", self.method)), "invalid method")
        require(self.path.startswith("/"), "path must start with /")
        require(isinstance(self.query, list) and all(
            isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(x, str) for x in p)
            for p in self.query), "invalid query pairs")
        for name in ("headers", "cookies"):
            mapping = getattr(self, name)
            require(isinstance(mapping, dict) and all(isinstance(k, str) and isinstance(v, str)
                    for k, v in mapping.items()), f"invalid {name}")
        require(all(k == k.lower() for k in self.headers), "header names must be lowercase")
        if "content-length" in self.headers:
            length = self.headers["content-length"]
            require(bool(re.fullmatch(r"[0-9]+", length)), "invalid Content-Length")
            if body_encoding is not None:
                require(int(length) == len(self.body.encode(body_encoding)), "Content-Length/body mismatch")
        require(self.timestamp is None or isinstance(self.timestamp, str) and bool(self.timestamp.strip()), "invalid timestamp")
        require(self.group_id is None or isinstance(self.group_id, str) and bool(self.group_id.strip()), "invalid group_id")
        require(self.split is None or self.split in ("train", "val", "test", "other_attack"), "invalid split")
        require(self.split not in ("train", "val", "test") or self.label in (BENIGN, SQLI), "other attack in main split")
        require(self.split != "other_attack" or self.label == OTHER_ATTACK, "invalid other_attack split")
        require(not (self.label_tier == "gold" and self.split == "train"), "gold cannot be in train")
        require(not processed or self.group_id is not None and self.split is not None, "processed metadata missing")
        require(self.id == hashlib.sha1(self.raw.encode("utf-8", "surrogatepass")).hexdigest(), "id/raw mismatch")
        from .rawhttp import parse_raw
        parsed = parse_raw(self.raw)
        require(all(getattr(self, k) == v for k, v in parsed.items()), "raw/parsed fields mismatch")

    def ml_parameters(self, selected_headers=()) -> list[tuple[str, str, str]]:
        """(location, name, value), without path or URL decoding.

        Form/JSON container syntax is parsed; %-decoding belongs to R2/R3.
        Headers must be explicitly selected. No header policy is assumed.
        JSON pointer names distinguish nested leaves, including array items.
        """
        if isinstance(selected_headers, str):
            raise TypeError("selected_headers must be a sequence of header names")
        out = [("query", k, v) for k, v in self.query]
        if self.content_type == "application/x-www-form-urlencoded":
            for part in self.body.split("&") if self.body else []:
                if part:
                    k, _, v = part.partition("=")
                    out.append(("form", k, v))
        elif self.content_type == "application/json" and self.body:
            def walk(value, pointer=""):
                if isinstance(value, dict):
                    for k, v in value.items():
                        walk(v, pointer + "/" + k.replace("~", "~0").replace("/", "~1"))
                elif isinstance(value, list):
                    for i, v in enumerate(value):
                        walk(v, pointer + "/" + str(i))
                else:
                    out.append(("json", pointer, value if isinstance(value, str) else json.dumps(value)))
            walk(json.loads(self.body))
        out.extend(("cookie", k, v) for k, v in self.cookies.items() if not SESSION_COOKIE.match(k))
        for k in dict.fromkeys(h.lower() for h in selected_headers):
            if k in self.headers:
                out.append(("header", k, self.headers[k]))
        return out

    def ml_values(self, selected_headers=()) -> list[str]:
        return [v for _, _, v in self.ml_parameters(selected_headers)]

    def dedup_values(self) -> list[str]:
        """Request content for dedup/audit, not a detection feature API.

        Retain body container and path to distinguish out-of-scope changes.
        """
        return [self.path] + self.values()

    def values(self) -> list[str]:
        """Legacy view: query + whole body + non-session cookies.

        Kept for compatibility; use ml_parameters() for parameter scoring and
        dedup_values() for dedup/audit. Never includes path or headers.
        """
        vals = [v for _, v in self.query]
        if self.body:
            vals.append(self.body)
        vals.extend(v for k, v in self.cookies.items() if not SESSION_COOKIE.match(k))
        return vals


def to_jsonl_line(s: Sample) -> str:
    return json.dumps(asdict(s), ensure_ascii=False, sort_keys=True)


def from_dict(d: dict) -> Sample:
    sample = Sample(**d)
    sample.validate()
    return sample


def read_jsonl(path: str) -> list[Sample]:
    """Đọc JSONL hoặc XZ, đối chiếu SHA-256 trên nội dung sau giải nén."""
    file = Path(path)
    if file.suffix == ".jsonl" and not file.exists() and file.with_suffix(".jsonl.xz").is_file():
        file = file.with_suffix(".jsonl.xz")
    compressed = file.suffix == ".xz"
    name = file.name.removesuffix(".xz")
    manifest = file.parent / "manifest.json"
    expected = None
    if manifest.is_file():
        files = json.loads(manifest.read_text(encoding="utf-8")).get("files", {})
        expected = files.get(name)
        if name in {"train.jsonl", "val.jsonl", "test.jsonl"} and not expected:
            raise ValueError(f"{manifest} thiếu SHA-256 của {name}")
    digest = hashlib.sha256()
    samples = []
    with (lzma.open if compressed else open)(file, "rb") as f:
        for line in f:
            digest.update(line)
            if line.strip():
                samples.append(from_dict(json.loads(line.decode("utf-8"))))
    if expected and digest.hexdigest() != expected:
        raise ValueError(
            f"{file} không khớp SHA-256 trong {manifest}. "
            "Sao lưu bản cũ và dùng đúng bộ dữ liệu cùng phiên bản."
        )
    return samples


def write_jsonl(samples: list[Sample], path: str) -> str:
    """Ghi file tất định (sắp theo id) và trả về SHA-256 của file."""
    samples = sorted(samples, key=lambda s: s.id)
    for sample in samples:
        sample.validate(processed=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for s in samples:
            f.write(to_jsonl_line(s) + "\n")
    return sha256_file(path)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
