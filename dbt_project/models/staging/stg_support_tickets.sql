{{ config(materialized='view') }}

select
    ticket_id,
    customer_id,
    body,
    cast(ts as timestamp) as ts
from {{ source('tokenized', 'support_tickets') }}
