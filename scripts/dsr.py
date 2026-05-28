"""CLI: process a Data Subject Request for one customer_id.

Run:
    python -m scripts.dsr c_00042
"""
import argparse
from pathlib import Path
import duckdb
from src.dsr.simulator import execute_dsr
from src.vault.tokenizer import Vault

# Static dependency list. In production this would come from a Marquez lineage query.
TARGET_TABLES = [
    "raw.customers",
    "raw.orders",
    "raw.support_tickets",
    "tokenized.customers",
    "tokenized.orders",
    "tokenized.support_tickets",
    "analytics.fct_customer_lifetime",
]


def main():
    base_dir = Path(__file__).resolve().parents[1]
    db_path = str(base_dir / "data" / "duckdb" / "warehouse.duckdb")
    vault_path = str(base_dir / "data" / "vault" / "vault.sqlite")
    audit_path = str(base_dir / "data" / "audit" / "dsr.jsonl")

    parser = argparse.ArgumentParser()
    parser.add_argument("customer_id")
    args = parser.parse_args()

    # 1. Look up the raw PII for this customer (we need them to call vault.forget)
    con = duckdb.connect(db_path, read_only=True)
    raw = con.execute(
        "select email, phone, full_name, address, dob from raw.customers where customer_id = ?",
        [args.customer_id],
    ).fetchone()
    con.close()
    if raw is None:
        print(f"no such customer: {args.customer_id}")
        return
    email, phone, full_name, address, dob = raw

    # 2. Delete rows across all known tables
    total = execute_dsr(
        customer_id=args.customer_id,
        db_path=db_path,
        target_tables=TARGET_TABLES,
        audit_path=audit_path,
    )
    print(f"deleted {total} rows across {len(TARGET_TABLES)} tables")

    # 3. Forget the tokens in the vault
    vault = Vault(vault_path)
    n_forgotten = 0
    for pii_type, value in [
        ("email", email), ("phone", phone), ("name", full_name),
        ("address", address), ("dob", dob),
    ]:
        if value:
            n_forgotten += vault.forget(pii_type, value)
    print(f"forgot {n_forgotten} token mappings")
    vault.close()


if __name__ == "__main__":
    main()
