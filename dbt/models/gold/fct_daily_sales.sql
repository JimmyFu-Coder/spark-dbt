select
    order_date,
    count(*)        as order_count,
    sum(amount)     as total_amount,
    avg(amount)     as avg_amount
from {{ ref('stg_orders') }}
group by order_date
