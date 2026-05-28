{{ config(materialized='table') }}

with order_stats as (
    select
        customer_id,
        count(*) as total_orders,
        sum(amount) as total_spend,
        max(ts) as last_order_at
    from {{ ref('stg_orders') }}
    group by customer_id
)
select
    c.customer_id,
    c.email,           -- token
    c.country,
    coalesce(o.total_orders, 0) as total_orders,
    coalesce(o.total_spend, 0.0) as total_spend,
    o.last_order_at
from {{ ref('stg_customers') }} c
left join order_stats o using (customer_id)
