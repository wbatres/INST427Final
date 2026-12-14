-- Optimization: index added for query 2 
CREATE INDEX IF NOT EXISTS idx_rental_inventory_date
ON rental (inventory_id, rental_date);
ANALYZE rental;

-- Query 1: rentals in the past 6 months 
WITH customer_rentals AS (SELECT
	c.customer_id, c.first_name, c.last_name, 
	f.title, r.rental_date, r.return_date, 
	ROW_NUMBER() OVER(
		PARTITION BY c.customer_id ORDER BY r.rental_date) AS rental_rank
	
	FROM customer c 
	JOIN rental r ON c.customer_id = r.customer_id
	JOIN inventory i ON r.inventory_id = i.inventory_id
	JOIN film f ON i.film_id = f.film_id

	 WHERE r.customer_id = :customer_code
        AND r.rental_date >= (
            SELECT MAX(rental_date) - INTERVAL '6 months'
            FROM rental
            WHERE customer_id = :customer_code
            )
        )

	
	SELECT customer_id, 
	CONCAT(last_name, ', ',first_name ) AS customer_name, 
	title, 
	rental_date, return_date, rental_rank
	FROM customer_rentals ORDER BY customer_id, rental_rank;

-- Query 2: optimized seasonal favorites
-- optimized top films per season, down from 48.16 ms to 26.90 ms
-- join and count in one step, with no extra sorting
WITH monthly_counts AS (
	-- group by film id instead of title text
	SELECT i.film_id,
		EXTRACT(YEAR FROM r.rental_date) AS rental_year,
		EXTRACT(MONTH FROM r.rental_date) AS rental_month,
		COUNT(*) AS rentals
	FROM rental r
	JOIN inventory i USING (inventory_id)
	GROUP BY 1, 2, 3 ), 
	seasons AS (
	SELECT film_id, rental_year, rentals,
		CASE
			WHEN rental_month BETWEEN 3 AND 5 THEN 'Spring'
			WHEN rental_month BETWEEN 6 AND 8 THEN 'Summer'
			WHEN rental_month BETWEEN 9 AND 11 THEN 'Fall'
			ELSE 'Winter'
		END AS calendar_season
	FROM monthly_counts
-- rank films within each season
), ranked AS (
	SELECT *, DENSE_RANK() OVER (
		PARTITION BY calendar_season ORDER BY rentals DESC) AS season_rank
	FROM seasons
)
SELECT INITCAP(f.title) AS "Film Title", r.rental_year AS "Season Year",
	r.calendar_season AS "Season"
FROM ranked r
-- look up titles last, only for the top films
JOIN film f USING (film_id)
WHERE r.season_rank = 1
ORDER BY r.rental_year, r.calendar_season, f.title;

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
       WHERE customer_id = :customer_code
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
WHERE c.customer_id =:customer_code

ORDER BY c.customer_id, ms.month_start; 

-- Query 4: top 5 movies by category
-- top 5 revenue generating movies within each film category 

-- revenue for each movie in the category
WITH film_category_revenue AS (
SELECT c.category_id, c.name AS category, f.film_id, f.title,
SUM(p.amount)AS total_revenue,
COUNT(DISTINCT r.rental_id) AS total_rentals

FROM category c
-- joins category -> film -> inventory -> rental -> payment
JOIN film_category fc ON c.category_id = fc.category_id
JOIN film f ON fc.film_id = f.film_id
JOIN inventory i ON f.film_id = i.film_id
JOIN rental r ON i.inventory_id = r.inventory_id
JOIN payment p oN r.rental_id = p.rental_id 
WHERE p.customer_id =:customer_code

GROUP BY c.category_id, c.name, f.film_id, f.title
),

-- rank movies on total revenue
ranked_films AS (
SELECT category, film_id, title, total_revenue, total_rentals, 

DENSE_RANK() OVER (
	-- restarts ranking for the categories
	PARTITION BY category
	ORDER BY total_revenue DESC ) AS revenue_rank
	-- highest is at rank 1
	FROM film_category_revenue
)

-- -- top 5 ranks
SELECT category, title, total_revenue, total_rentals, revenue_rank
FROM ranked_films
WHERE revenue_rank <=5 
ORDER BY category, revenue_rank, title;     






-- Automation trigger: block renting a copy that is already out
CREATE OR REPLACE FUNCTION prevent_double_rental()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    -- lock the copy so two rentals can't pass the check at once
    PERFORM 1 FROM inventory WHERE inventory_id = NEW.inventory_id FOR UPDATE;

    IF NEW.return_date IS NULL AND EXISTS (
        SELECT 1 FROM rental
        WHERE inventory_id = NEW.inventory_id
          AND return_date IS NULL
          AND rental_id <> NEW.rental_id
    ) THEN
        RAISE EXCEPTION 'Inventory copy % is already rented out', NEW.inventory_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS prevent_double_rental_trigger ON rental;
CREATE TRIGGER prevent_double_rental_trigger
BEFORE INSERT OR UPDATE OF inventory_id, return_date ON rental
FOR EACH ROW EXECUTE FUNCTION prevent_double_rental();

-- Audit trail: log every insert, update and delete on rental
CREATE TABLE IF NOT EXISTS rental_audit (
    audit_id   serial PRIMARY KEY,
    action     text NOT NULL,
    old_data   jsonb,
    new_data   jsonb,
    changed_by text DEFAULT current_user,
    changed_at timestamptz DEFAULT now()
);

CREATE OR REPLACE FUNCTION log_rental_change()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO rental_audit (action, old_data, new_data)
    VALUES (TG_OP, to_jsonb(OLD), to_jsonb(NEW));
    RETURN NULL;
END;
$$;

DROP TRIGGER IF EXISTS rental_audit_trigger ON rental;
CREATE TRIGGER rental_audit_trigger
AFTER INSERT OR UPDATE OR DELETE ON rental
FOR EACH ROW EXECUTE FUNCTION log_rental_change();

-- Automation trigger test, it should fail with "already rented out"
INSERT INTO rental (rental_date, inventory_id, customer_id, staff_id)
SELECT now(), inventory_id, customer_id, staff_id
FROM rental WHERE return_date IS NULL LIMIT 1;

-- Audit trail verification test, it should return one "UPDATE" row with the old and new return dates
BEGIN;
UPDATE rental SET return_date = now()
WHERE rental_id = (SELECT MIN(rental_id) FROM rental);
SELECT * FROM rental_audit ORDER BY audit_id DESC LIMIT 1;

ROLLBACK; --undoes the test
