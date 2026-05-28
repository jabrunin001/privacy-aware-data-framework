# Data Lineage Map (Generated from OpenLineage events)

```mermaid
flowchart TD
  %% Datasets (Nodes)
  analytics_fct_customer_lifetime["DB: analytics.fct_customer_lifetime"]
  analytics_stg_customers["DB: analytics.stg_customers"]
  analytics_stg_orders["DB: analytics.stg_orders"]
  analytics_stg_support_tickets["DB: analytics.stg_support_tickets"]
  raw_customers["DB: raw.customers"]
  raw_orders["DB: raw.orders"]
  raw_support_tickets["DB: raw.support_tickets"]
  tokenized_customers["DB: tokenized.customers"]
  tokenized_orders["DB: tokenized.orders"]
  tokenized_support_tickets["DB: tokenized.support_tickets"]

  %% Jobs (Processes)
  job_dbt_fct_customer_lifetime["Job: dbt.fct_customer_lifetime"]
  job_dbt_stg_customers["Job: dbt.stg_customers"]
  job_dbt_stg_orders["Job: dbt.stg_orders"]
  job_dbt_stg_support_tickets["Job: dbt.stg_support_tickets"]
  job_tokenize_warehouse["Job: tokenize_warehouse"]

  %% Connections
  analytics_stg_customers --> job_dbt_fct_customer_lifetime
  analytics_stg_orders --> job_dbt_fct_customer_lifetime
  job_dbt_fct_customer_lifetime --> analytics_fct_customer_lifetime
  job_dbt_stg_customers --> analytics_stg_customers
  job_dbt_stg_orders --> analytics_stg_orders
  job_dbt_stg_support_tickets --> analytics_stg_support_tickets
  job_tokenize_warehouse --> tokenized_customers
  job_tokenize_warehouse --> tokenized_orders
  job_tokenize_warehouse --> tokenized_support_tickets
  raw_customers --> job_tokenize_warehouse
  raw_orders --> job_tokenize_warehouse
  raw_support_tickets --> job_tokenize_warehouse
  tokenized_customers --> job_dbt_stg_customers
  tokenized_orders --> job_dbt_stg_orders
  tokenized_support_tickets --> job_dbt_stg_support_tickets
```
