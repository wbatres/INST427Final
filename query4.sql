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
)