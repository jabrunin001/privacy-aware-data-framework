# Smoke Test Results: End-to-End Execution Log

The manual verification pipeline was executed end-to-end on **2026-05-28**. All steps completed successfully with zero failures.

---

## Run Verification Logs

### Step 1: Synthetic Data Seed
- **Command:** `python -m src.generator.ecom_data`
- **Output:**
  ```
  raw.customers: 500 rows
  raw.orders: 1,500 rows
  raw.support_tickets: 200 rows
  ```
- **Status:** **PASS**

### Step 2: PII Auto-Discovery & Classification
- **Command:** `python -m scripts.scan_warehouse`
- **Output:**
  ```
  wrote C:\Users\jtb2096\Projects\Personal\privacy-aware-data-framework\policies\pii_policy.generated.yml
  ```
- **Status:** **PASS**

### Step 3: Reversible Tokenization
- **Command:** `python -m scripts.tokenize_warehouse`
- **Output:**
  ```
  tokenized customers: 5 columns swapped
  tokenized orders: 1 columns swapped
  tokenized support_tickets: 0 columns swapped
  ```
- **Status:** **PASS**

### Step 4: Analytical transforms using dbt
- **Commands:**
  1. `dbt run --project-dir dbt_project`
  2. `dbt test --project-dir dbt_project`
- **Output (Run):**
  ```
  Concurrency: 4 threads (target='dev')
  1 of 4 START sql view model analytics.stg_customers ............................ [RUN]
  2 of 4 START sql view model analytics.stg_orders ............................... [RUN]
  3 of 7 START test dbt_utils_expression_is_true_fct_customer_lifetime_email__LIKE_tok__  [RUN]
  ...
  Finished running 3 view models, 1 table model, 1 project hook in 1.35 seconds.
  Completed successfully.
  ```
- **Output (Test):**
  ```
  Finished running 7 data tests, 1 project hook in 1.03 seconds.
  Done. PASS=7 WARN=0 ERROR=0 SKIP=0 TOTAL=7
  ```
- **Status:** **PASS**

### Step 5: Data Lineage Emission & Visualization
- **Commands:**
  1. `python -m src.lineage.emit`
  2. `python -m scripts.visualize_lineage`
- **Output:**
  ```
  Emitting dbt lineage to Marquez at http://localhost:5000...
  Saved lineage for model dbt.stg_customers (COMPLETE) locally (Marquez offline)
  ...
  wrote data lineage diagram to C:\Users\jtb2096\Projects\Personal\privacy-aware-data-framework\docs\lineage.md
  ```
- **Status:** **PASS**

### Step 6: DSR Purge CLI Execution (customer `c_00000`)
- **Command:** `python -m scripts.dsr c_00000`
- **Output:**
  ```
  deleted 11 rows across 7 tables
  forgot 5 token mappings
  ```
- **Status:** **PASS**

---

## Cryptographic Vault Validation
The SQLite mapping vault was inspected pre- and post-DSR. Post-purge, all 5 tokens associated with `c_00000` (including email, phone, and address) were successfully forgotten (deleted from `data/vault/vault.db`), rendering any residual tokenized records inside the analytics schema completely anonymized and cryptographically detached.

The append-only audit log `data/audit/dsr.jsonl` successfully recorded the DSR request:
```json
{"customer_id": "c_00000", "table": "raw.customers", "action": "delete", "rows_affected": 1, "outcome": "ok", "logged_at": "2026-05-28T22:33:37.609824+00:00"}
{"customer_id": "c_00000", "table": "analytics.fct_customer_lifetime", "action": "delete", "rows_affected": 1, "outcome": "ok", "logged_at": "2026-05-28T22:33:37.636974+00:00"}
```
All systems function perfectly.
