"""Reversible tokenization vault backed by SQLite.

Deterministic: same (pii_type, raw_value) -> same token. Joins keep working.
"""
import hashlib
import sqlite3
from pathlib import Path


SCHEMA = """
create table if not exists vault (
    pii_type text not null,
    raw_value text not null,
    token text not null,
    primary key (pii_type, raw_value)
);
create index if not exists vault_token_idx on vault (pii_type, token);
"""


def _make_token(pii_type: str, raw_value: str) -> str:
    h = hashlib.sha256(f"{pii_type}|{raw_value}".encode("utf-8")).hexdigest()
    return f"tok_{h[:32]}"


class Vault:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def tokenize(self, pii_type: str, raw_value: str) -> str:
        if raw_value is None:
            return None
        cur = self.conn.execute(
            "select token from vault where pii_type = ? and raw_value = ?",
            (pii_type, raw_value),
        )
        row = cur.fetchone()
        if row:
            return row[0]
        token = _make_token(pii_type, raw_value)
        self.conn.execute(
            "insert into vault (pii_type, raw_value, token) values (?, ?, ?)",
            (pii_type, raw_value, token),
        )
        self.conn.commit()
        return token

    def detokenize(self, pii_type: str, token: str) -> str | None:
        cur = self.conn.execute(
            "select raw_value from vault where pii_type = ? and token = ?",
            (pii_type, token),
        )
        row = cur.fetchone()
        return row[0] if row else None

    def forget(self, pii_type: str, raw_value: str) -> int:
        cur = self.conn.execute(
            "delete from vault where pii_type = ? and raw_value = ?",
            (pii_type, raw_value),
        )
        self.conn.commit()
        return cur.rowcount

    def close(self):
        self.conn.close()
