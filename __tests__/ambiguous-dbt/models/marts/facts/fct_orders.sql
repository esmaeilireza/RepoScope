{{ config(materialized='table') }}

with orders as (
    select * from {{ ref('stg_orders') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

final as (
    select
        o.order_id,
        o.customer_id,  -- Natural key join - Kimball violation
        c.first_name,
        c.last_name,
        c.email,
        o.order_date,
        o.status,
        o.total_amount
    from orders o
    inner join customers c on o.customer_id = c.customer_id
)

select * from final