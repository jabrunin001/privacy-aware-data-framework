"""DSR simulator: delete a customer's rows across all known tables, write audit log."""
import duckdb
from src.audit.log import append_entry


def execute_dsr(
    customer_id: str,
    db_path: str,
    target_tables: list[str],
    audit_path: str,
) -> int:
    total = 0
    con = duckdb.connect(db_path)
    for tbl in target_tables:
        cnt = con.execute(
            f"select count(*) from {tbl} where customer_id = ?", [customer_id]
        ).fetchone()[0]
        if cnt > 0:
            con.execute(f"delete from {tbl} where customer_id = ?", [customer_id])
        append_entry(audit_path, {
            "customer_id": customer_id,
            "table": tbl,
            "action": "delete",
            "rows_affected": cnt,
            "outcome": "ok",
        })
        total += cnt
    con.close()
    return total
