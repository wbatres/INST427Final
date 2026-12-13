-- writing query 3: needs to meet the recursive CTE requirement 
-- question to answer: 
	-- How much have I spent this year on rentals? 
	-- How much has each customer spent each month and what are the totals? 
	-- the "spending over time" will be the recursive CTE 

-- making month series to list the months between the first and last payment date
WITH RECURSIVE month_series AS (
    SELECT 
    -- need month 1
        DATE_TRUNC('month', MIN(payment_date)) :: date AS month_start 
        FROM payment

        UNION ALL

    -- finding each indiv month 
    SELECT (month_start + INTERVAL '1 month') :: date 
    FROM month_series

    -- only get months when current month is earlier than previous month
    WHERE month_start < 
        (SELECT DATE_TRUNC('month', MAX(payment_date)) :: date 
        FROM payment
        )
    ),

-- monthly spending
monthly_spend AS (
    SELECT customer_id, 
    DATE_TRUNC('month', payment_date) :: date AS month_start, 
    SUM(amount) AS monthly_total 
    FROM payment
    GROUP BY customer_id, DATE_TRUNC('month', payment_date) )
    


-- customers per month
SELECT 
	c.customer_id, c.first_name, ms.month_start, 
	-- if the customer didn't make any payments, show 0
	COALESCE(m.monthly_total,0) AS monthly_total,

	-- find the running total per month
	SUM (COALESCE(m.monthly_total,0)) OVER (
		PARTITION BY c.customer_id
		ORDER BY ms.month_start
	) AS running_total

FROM customer c 
CROSS JOIN month_series ms

LEFT JOIN monthly_spend m
ON c.customer_id = m.customer_id
AND ms.month_start = m.month_start

ORDER BY c.customer_id, ms.month_start;

-- testing and checking that it worked correctly
	-- noticed rows with a "0" in monthly_total, COALESCE worked
	-- customers monthly totals add up to running_totals, worked

-- need to test expected rows, returned rows: 2995
SELECT (SELECT COUNT(*) FROM customer) * (SELECT COUNT(DISTINCT DATE_TRUNC('month', payment_date))
FROM payment)
AS expected;
-- returns 2995!	
	

