{{ config(materialized='view') }}

select
    order_id,
    customer_id,
    email,
    product,
    amount,
    cast(ts as timestamp) as ts
from {{ source('tokenized', 'orders') }}
