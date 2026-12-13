-- writing query 3: needs to meet the recursive CTE requirement 
-- question to answer: 
	-- How much have I spent this year on rentals? 
	-- How much has each customer spent each month and what are the totals? 
	-- the "spending over time" will be the recursive CTE 

-- customers per month
SELECT 
	c.customer_id, c.first_name, month_start, 
	-- if the customer didn't make any payments, show 0
	COALESCE(m.monthly_total,0) AS monthly_total,

	-- find the running total per month
	SUM (COALESCE(monthly_total,0)) OVER (
		PARTITION BY c.customer_id
		ORDER BY month_start
	) AS running_total

FROM customer c 
-- CROSS JOIN list of months between payment dates 
-- need to join monthly spend on the list of months 

LEFT JOIN monthly_spend m
ON c.customer_id = m.customer_id

LEFT JOIN m ON month_start = month_start 
ORDER BY c.customer_id, ms.month_start;

	
	
