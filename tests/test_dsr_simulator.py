import os
import tempfile
import duckdb
import pandas as pd
from src.dsr.simulator import execute_dsr
from src.audit.log import read_audit_log


def _setup_db(path: str) -> str:
    con = duckdb.connect(path)
    con.execute("create schema raw; create schema tokenized; create schema analytics")
    con.execute("create table raw.customers as select 'c_1' as customer_id, 'alice@x.com' as email")
    con.execute("create table tokenized.customers as select 'c_1' as customer_id, 'tok_xx' as email")
    con.execute("create table analytics.fct_customer_lifetime as select 'c_1' as customer_id, 'tok_xx' as email")
    con.close()
    return path


def test_execute_dsr_deletes_across_layers():
    with tempfile.NamedTemporaryFile(suffix=".duckdb", delete=False) as f:
        db = f.name
    if os.path.exists(db):
        os.unlink(db)
    try:
        _setup_db(db)
        n_deleted = execute_dsr(
            customer_id="c_1",
            db_path=db,
            target_tables=["raw.customers", "tokenized.customers", "analytics.fct_customer_lifetime"],
            audit_path=db + ".audit.jsonl",
        )
        assert n_deleted == 3
        con = duckdb.connect(db, read_only=True)
        for tbl in ["raw.customers", "tokenized.customers", "analytics.fct_customer_lifetime"]:
            assert con.execute(f"select count(*) from {tbl}").fetchone()[0] == 0
        con.close()
    finally:
        if os.path.exists(db):
            os.unlink(db)
        if os.path.exists(db + ".audit.jsonl"):
            os.unlink(db + ".audit.jsonl")


def test_audit_log_records_each_delete():
    with tempfile.NamedTemporaryFile(suffix=".duckdb", delete=False) as f:
        db = f.name
    if os.path.exists(db):
        os.unlink(db)
    audit = db + ".audit.jsonl"
    try:
        _setup_db(db)
        execute_dsr(
            customer_id="c_1",
            db_path=db,
            target_tables=["raw.customers", "tokenized.customers"],
            audit_path=audit,
        )
        entries = read_audit_log(audit)
        assert len(entries) == 2
        assert all(e["customer_id"] == "c_1" for e in entries)
        assert {e["table"] for e in entries} == {"raw.customers", "tokenized.customers"}
    finally:
        if os.path.exists(db):
            os.unlink(db)
        if os.path.exists(audit):
            os.unlink(audit)
