git s
# Global variable holding the customers unique identifier in the SQL database (customer_id)
global customer_code

# Connection from Streamlit to SQL Pagila Database
@st.cache_resource
def get_engine():
    # Creates a function to create a connection string from the secrets.toml file
    db_config = st.secrets["postgres"]["URL"]
    return create_engine(db_config)

engine = get_engine()

# SQL Script definition used for credentials_populator function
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