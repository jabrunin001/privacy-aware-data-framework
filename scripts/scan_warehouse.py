"""Scan every raw table in DuckDB, emit pii_policy.generated.yml."""
import duckdb
import yaml
from pathlib import Path
from src.detect.pii_scanner import scan_table


def main():
    base_dir = Path(__file__).resolve().parents[1]
    db_path = str(base_dir / "data" / "duckdb" / "warehouse.duckdb")
    out_path = base_dir / "policies" / "pii_policy.generated.yml"

    con = duckdb.connect(db_path, read_only=True)
    tables = con.execute("select table_name from information_schema.tables where table_schema = 'raw'").fetchall()
    policy: dict = {"version": 1, "tables": {}}
    for (tbl,) in tables:
        rows = con.execute(f"select * from raw.{tbl} limit 100").df().to_dict(orient="records")
        findings = scan_table(tbl, rows)
        if not findings:
            continue
        # Default tier: 'restricted' for direct identifiers, 'sensitive' for free-text-NER hits
        cols: dict = {}
        for f in findings:
            tier = "restricted" if f.detection_source != "ner" else "sensitive"
            cols[f.column] = {
                "pii_type": f.pii_type.value,
                "tier": tier,
                "detection_source": f.detection_source,
                "retention_days": 365,
            }
        policy["tables"][tbl] = {"columns": cols}
    
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as f:
        yaml.safe_dump(policy, f, sort_keys=False)
    print(f"wrote {out_path}")
    con.close()


if __name__ == "__main__":
    main()
