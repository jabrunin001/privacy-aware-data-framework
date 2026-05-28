{{ config(materialized='view') }}

select
    customer_id,
    email,        -- already a token
    phone,        -- already a token
    full_name,    -- already a token
    address,      -- already a token
    country,
    dob,          -- already a token
    cast(signup_date as date) as signup_date
from {{ source('tokenized', 'customers') }}
