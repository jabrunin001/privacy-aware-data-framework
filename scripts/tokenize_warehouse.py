"""Apply the PII policy: create raw.* mirror tables in 'tokenized' schema with restricted columns swapped to tokens."""
import duckdb
import yaml
from pathlib import Path
from src.vault.tokenizer import Vault
from src.lineage.emit import emit_complete


def main():
    base_dir = Path(__file__).resolve().parents[1]
    db_path = str(base_dir / "data" / "duckdb" / "warehouse.duckdb")
    vault_path = str(base_dir / "data" / "vault" / "vault.sqlite")
    policy_path = base_dir / "policies" / "pii_policy.yml"

    with open(policy_path) as f:
        policy = yaml.safe_load(f)

    vault = Vault(vault_path)
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS tokenized")

    for tbl, spec in policy.get("tables", {}).items():
        cols = spec.get("columns", {})
        restricted = [c for c, meta in cols.items() if meta.get("tier") == "restricted"]
        df = con.execute(f"select * from raw.{tbl}").df()
        for col in restricted:
            if col in df.columns:
                pii_type = cols[col]["pii_type"]
                df[col] = df[col].apply(lambda v: vault.tokenize(pii_type, v) if v is not None else None)
        con.register("tmp", df)
        con.execute(f"CREATE OR REPLACE TABLE tokenized.{tbl} AS SELECT * FROM tmp")
        con.unregister("tmp")
        print(f"tokenized {tbl}: {len(restricted)} columns swapped")

    con.close()
    vault.close()

    # Emit tokenization step lineage
    emit_complete(
        'tokenize_warehouse',
        inputs=['raw.customers', 'raw.orders', 'raw.support_tickets'],
        outputs=['tokenized.customers', 'tokenized.orders', 'tokenized.support_tickets']
    )


if __name__ == "__main__":
    main()
