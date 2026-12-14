import streamlit as st 
import pandas as pd
import re
from sqlalchemy import create_engine, text

# Global variable holding the customers unique identifier in the SQL database (customer_id)
global customer_code

# Connection from Streamlit to SQL Pagila Database
@st.cache_resource
def get_engine():
    # Creates a function to create a connection string from the secrets.toml file
    db_config = st.secrets["postgres"]["URL"]
    return create_engine(db_config)

engine = get_engine()

# SQL Script definition used forgit status credentials_populator function
password_auth_query = text("""
    SELECT email, user_password
    FROM customer 
    WHERE email = :email
    AND user_password = :password 
""")

# SQL Script definition used for customer_information function
customer_info = text("""
    SELECT customer_id AS "Customer ID", first_name  AS "First Name", last_name AS "Last Name", email AS "Email", create_date AS "Account Creation Date"
    FROM customer 
    WHERE email = :email
""")

# SQL Script definition used for customer_rental_history function
rental_history = text("""
    SELECT INITCAP(f.title) AS "Title", c.name AS "Category", TO_CHAR(r.rental_date, 'Mon DD, YYYY') AS "Rented On", TO_CHAR(r.return_date, 'Mon DD, YYYY') AS "Returned On", r.rental_id AS "Rental Code"
    FROM rental r
    JOIN inventory i USING (inventory_id)
    JOIN film f USING (film_id)
    JOIN film_category fc USING (film_id)
    JOIN category c USING (category_id)
    WHERE customer_id = 1 
""")

# SQL Script definition used for six_month_rental function
past_6month_rentals = text("""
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
""")

# SQL Script definition used for seaonal_favorites function
all_time_seasonal_favorites = text("""
-- Creates a CTE that extracts the year and date of the rental as well as its inventory_id and title
WITH rental_year_month AS (
	SELECT inventory_id, title,
		EXTRACT(YEAR FROM rental_date) AS rental_year,
		EXTRACT(MONTH FROM rental_date) AS rental_month
	FROM rental
	JOIN inventory USING(inventory_id)
	JOIN film USING(film_id)
	ORDER BY title, rental_year, rental_month DESC
), same_month_count AS (
-- Creates a CTE to count the number of times a film was rented within the same month and year
	SELECT title, rental_year, rental_month, COUNT(title) AS film_rented_within_month
	FROM rental_year_month
	GROUP BY title , rental_year, rental_month
	ORDER BY title, rental_year, rental_month ,film_rented_within_month DESC
), calendar_seasons AS (
-- Creates a CTE to label the films by they calendar season based on the month the film was rented
	SELECT title, rental_year, rental_month, film_rented_within_month,
		CASE 
			WHEN rental_month BETWEEN 3 AND 5 THEN 'Spring'
			WHEN rental_month BETWEEN 6 AND 8 THEN 'Summer'
			WHEN rental_month BETWEEN 9 AND 11 THEN 'Fall'
			ELSE 'Winter'
		END AS calendar_season
	FROM same_month_count
), seasons_ranked_films AS (
-- CTE that utilizes a window function to rank the films within the same season, the films
-- with the most rentals will be ranked first. Ties are counted if films share number 1
-- spot within their respective calendar season
	SELECT title, rental_year, rental_month, film_rented_within_month, calendar_season,
		DENSE_RANK() OVER (PARTITION BY calendar_season ORDER BY film_rented_within_month DESC) AS seasons_films_ranked
	FROM calendar_seasons
), top_films_per_season AS (
-- CTE to extract the films at the top of their ranking within their respective calendar season
	SELECT * 
	FROM seasons_ranked_films
	WHERE seasons_films_ranked = 1
)
-- Query to display the top films per season, respective to their calendar year
SELECT INITCAP(title) AS "Film Title", rental_year AS "Season Year", calendar_season AS "Season"
FROM top_films_per_season
ORDER BY rental_year, calendar_season, title;
""")

customer_monthly_rentals = text("""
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
""")

top_category_revenue = text(""" 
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
""")

# Function to validates user input to check for SQL injections using regular expressions
def user_input_verification(user_input):
    ver_regex = r"""
    \bSELECT\b.*\bFROM\b |
    \bINSERT\s+INTO\b |
    \bDELETE\s+FROM\b |
    \bUPDATE\b.*\bSET\b |
    \bDROP\s+TABLE\b |
    \bALTER\s+TABLE\b |
    \bTRUNCATE\s+TABLE\b |
    \bUNION\s+(ALL\s+)?SELECT\b |
    \b(OR|AND)\s+\d+\s*\d+ |
    -- |
    /\* |
    \*/ |
    ;
    """
    return bool(re.search(
        ver_regex, 
        user_input,
        re.IGNORECASE | re.VERBOSE | re.DOTALL
    ))

# Runs SQL script using parameters to filter within customers table, returns true if 
# a user is found and false if no one was found matching the credentials provided
def credentials_populator(email, password):
    params = {"email": email,"password": password}
    df = pd.read_sql(password_auth_query, engine, params=params)
    return df.empty


# Runs SQL script using username (users email address) to filter for their customer information
# within the customer table - then sets the global variable -customer_code- to the customer ID returned
# populates the dashboard with a two row table of the data
def customer_information(username):
    params = {"email": username}
    customer_df = pd.read_sql(customer_info, engine, params=params)
    st.table(customer_df, border="horizontal")
    global customer_code
    customer_code = customer_df.at[0,"Customer ID"]

def six_month_rentals():
   global customer_code
   params = {"customer_code": customer_code}
   recent_rentals_df = pd.read_sql(past_6month_rentals, engine, params=params)
   st.dataframe(recent_rentals_df, use_container_width = True)

# Runs SQL script to return the customers entire rental history using their customer code
# populates the dashboard with a table of the data
def customer_rental_history():
    global customer_code
    params = {"customer_code": customer_code}
    customer_rental_history_df = pd.read_sql(rental_history, engine, params=params)
    st.table(customer_rental_history_df, border=True)

# Runs SQL script to display the all time seasonal favorites 
# populates the dashboard with a dataframe of the data 
def seaonal_favorites():
    yearly_seasonal_favorites_df = pd.read_sql(all_time_seasonal_favorites, engine)
    st.dataframe(yearly_seasonal_favorites_df, use_container_width=True)

# Runs SQL script to display the customers monthly spending habits 
# populates the dashboard with a dataframe
def monthly_customer_spending():
   global customer_code
   params = {"customer_code": customer_code}
   customer_monthly_spending_df = pd.read_sql(customer_monthly_rentals, engine, params=params)
   st.dataframe(customer_monthly_spending_df, use_container_width=True)
 

# Runs SQL script to display the category and their corresponding revenue 
# populates the dashboard with a dataframe
def category_revenue():
   global customer_code
   params = {"customer_code": customer_code}
   category_revenue_df = pd.read_sql(top_category_revenue, engine, params=params)
   st.dataframe(category_revenue_df, use_container_width=True)
  

    