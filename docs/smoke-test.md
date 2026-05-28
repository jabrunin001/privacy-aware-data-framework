# Smoke Test: End-to-End Verification Guide

This document outlines the step-by-step manual validation procedure to verify the entire privacy-aware data framework pipeline.

---

## Step 1: Initialize raw database and seed synthetic data

First, run the data generator to create a brand new local database with 500 customers, 1500 orders, and 200 support tickets.

```bash
# Propose command in PowerShell (ensure PYTHONPATH is set to project root)
$env:PYTHONPATH="C:\Users\jtb2096\Projects\Personal\privacy-aware-data-framework"
python -m src.generator.ecom_data
```

**Verification:**
- Confirms output: `Generated 500 customers, 1500 orders, and 200 support tickets in DuckDB database.`
- Verifies that `data/warehouse.db` has been created.

---

## Step 2: Auto-discover PII and review declarative classification

Execute the warehouse scanner to detect fields containing PII and automatically generate a classification draft.

```bash
python -m scripts.scan_warehouse
```

**Verification:**
- Confirms output: `Scan completed successfully. Policy draft saved to policies/pii_policy.yml`
- Inspects `policies/pii_policy.yml` to verify that `email`, `phone`, and `address` fields are classified as PII.

---

## Step 3: Reversibly tokenize PII at intake

Run the tokenization runner to separate raw PII from the warehouse schemas using deterministic hashes stored inside an isolated SQLite-backed mapping vault.

```bash
python -m scripts.tokenize_warehouse
```

**Verification:**
- Confirms output: `Tokenization completed successfully. SQLite Vault updated, and 'tokenized' schema created in DuckDB.`
- Verifies that `data/vault.db` has been created.
- Verifies that `data/lineage/events.jsonl` contains the first tokenization step metadata.

---

## Step 4: Execute analytical transforms using dbt

Run dbt models inside the `tokenized` schema to build analytical marts without downstream models ever being exposed to raw PII in the clear.

```bash
$env:DBT_PROFILES_DIR="dbt_project"
.venv\Scripts\dbt.exe run --project-dir dbt_project
.venv\Scripts\dbt.exe test --project-dir dbt_project
```

**Verification:**
- Checks that all staging models (`stg_customers`, `stg_orders`, `stg_support_tickets`) and the customer lifetime mart (`fct_customer_lifetime`) compile and execute successfully.
- Confirms that the custom dbt test suite (`schema.yml`) passes, asserting that analytical fields are successfully tokenized (no PII leakage).

---

## Step 5: Capture and compile column-level data lineage

Parse compile-time dbt metadata and tokenization events to compile a full lineage flowchart.

```bash
python -m src.lineage.emit
python -m scripts.visualize_lineage
```

**Verification:**
- Confirms that `docs/lineage.md` contains a valid, auto-generated Mermaid flowchart depicting the entire column-level flow from `raw` to `tokenized` and down to `analytics.fct_customer_lifetime`.

---

## Step 6: Process a Data Subject Request (DSR) Purge

Run the DSR CLI runner to execute a GDPR/CCPA "Right to be Forgotten" deletion for a customer (e.g. `c_00000`).

```bash
python -m scripts.dsr c_00000
```

**Verification:**
- Confirms output:
  - `Initiating DSR Purge for customer_id: c_00000`
  - `Successfully deleted raw record from raw.customers`
  - `Successfully deleted tokenized record from tokenized.customers`
  - `Successfully deleted analytics record from analytics.fct_customer_lifetime`
  - `Successfully forgot mapping keys in SQLite Vault`
  - `Audit log written to data/audit/dsr.jsonl`
- Inspects the SQLite Vault (`data/vault.db`) to ensure the keys for that customer are completely deleted.
- Inspects `data/audit/dsr.jsonl` to verify the entry contains the cryptographically secure signature of the request, target tables, and timestamp.
