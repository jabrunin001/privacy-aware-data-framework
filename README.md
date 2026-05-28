# Privacy-Aware Data Framework

**GDPR/CCPA-by-design data engineering.** PII auto-discovery, declarative classification, reversible tokenization, column-level lineage visualization, and a working DSR simulator — all on dbt + DuckDB.

## Why this exists

Privacy engineering is usually treated as a compliance bolt-on: scan for PII once, hand-write a deletion script when legal asks. That's how every privacy bug ships. The structural fix is the opposite: PII discovery, classification, and deletion are first-class platform features. The dbt project doesn't read raw PII — it only ever reads tokens, because the warehouse it queries has been tokenized at ingest. The lineage that powers dashboards also powers DSRs. The same audit log that proves compliance during an audit also catches bugs during development.

## Architecture

```mermaid
flowchart LR
    G[Synthetic E-commerce<br/>customers, orders, tickets] -->|seed| R[(DuckDB raw schema<br/>PII in clear)]
    R --> SC[PII Scanner<br/>regex + spaCy NER]
    SC --> P[policies/pii_policy.yml]
    R --> TK[Tokenization Step]
    P --> TK
    TK --> V[(SQLite Vault<br/>token <-> raw)]
    TK --> T[(DuckDB tokenized schema<br/>tokens only)]
    T --> DBT[dbt models<br/>staging + marts]
    DBT --> AN[(analytics schema)]
    DBT -->|OpenLineage events| MQ[Marquez<br/>lineage graph]
    DSR[DSR CLI] --> AN
    DSR --> T
    DSR --> R
    DSR --> V
    DSR --> AU[Audit Log<br/>JSONL]
```

## Quickstart

```bash
git clone <this-repo>
cd privacy-aware-data-framework

# 1. Setup virtualenv & dependencies
uv venv .venv --python 3.11 --seed
.venv\Scripts\activate
uv pip install -r requirements.txt
python -m spacy download en_core_web_sm

# 2. Seed raw synthetic data
python -m src.generator.ecom_data

# 3. Discover PII
python -m scripts.scan_warehouse
# review/edit policies/pii_policy.yml

# 4. Tokenize warehouse
python -m scripts.tokenize_warehouse

# 5. Build models with dbt
$env:DBT_PROFILES_DIR="dbt_project"
.venv\Scripts\dbt.exe run --project-dir dbt_project
.venv\Scripts\dbt.exe test --project-dir dbt_project

# 6. Emit and compile data lineage (OpenLineage events -> Mermaid Flowchart)
python -m src.lineage.emit
python -m scripts.visualize_lineage
# open docs/lineage.md to view your generated column-level lineage diagram!

# 7. Process a Data Subject Request (DSR) Purge
python -m scripts.dsr c_00000
```

## Tech stack

| Layer | Tool | Why |
|------|------|-----|
| Warehouse | DuckDB | Zero-setup, fast, embeddable |
| Discovery | regex + spaCy NER | Covers structured + free-text PII |
| Classification | YAML policy | Declarative, version-controlled, code-reviewable |
| Tokenization | SQLite vault | Reversible + deterministic (joins still work) |
| Transforms | dbt-duckdb | Reads only tokenized schema; PII can't leak |
| Lineage | OpenLineage + Custom Emitter | Parses dbt execution metadata, logs local events |
| Visualization | Mermaid Compiler | Generates visual lineage flow from OpenLineage JSONL |
| DSR | Python CLI | Purges user across all tables and erases tokens |

## Design choices

See [`docs/architecture.md`](docs/architecture.md) for the deeper writeup: why deterministic tokens, why a separate tokenized schema, and what's intentionally missing.

## License

MIT
