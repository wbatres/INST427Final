import streamlit as st 
import pandas as pd
from sqlalchemy import create_engine, text

# Connection from Streamlit to SQL Pagila Database
@st.cache_resource
def get_engine():
    # Creates a function to create a connection string from the secrets.toml file
    db_config = st.secrets["postgres"]["URL"]
    return create_engine(db_config)

engine = get_engine()

# Password Authentication Query 
password_auth_query = text("""
    SELECT email, user_password
    FROM customer 
    WHERE email = :email
    AND user_password = :password 
""")

customer_info = text("""
    SELECT customer_id, first_name, last_name, email, create_date
    FROM customer 
    WHERE email = :email
""")

def credentials_populator(email, password):
    params = {"email": email,"password": password}
    df = pd.read_sql(password_auth_query, engine, params=params)
    return df.empty

def customer_information(username):
    params = {"email": username}
    customer_df = pd.read_sql(customer_info, engine, params=params)
    st.table(customer_df, border="horizontal")

