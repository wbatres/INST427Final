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

-- testing 
-- looks correct, when a new category starts the rank is at 1
-- rank 1 has the highest revenue compared to the others
-- checking every category has rankings

-- SELECT category, MIN(revenue_rank), MAX(revenue_rank), COUNT(*) number_of_movies
-- FROM ranked_films
-- GROUP BY category
-- ORDER BY category;

-- SELECT COUNT(*)FROM category;
-- returned 16, matches the query result
