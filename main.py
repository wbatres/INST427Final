import streamlit as st
import database


st.set_page_config(page_title="Final Project", layout="wide")
st.title("DVD4U", icon=":material/movie:", text_alignment="left")

# Using Session State to control login in page and dashboard page visability
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = None

if "show_six_month" not in st.session_state:
    st.session_state.show_six_month = False

if "show_seasonal" not in st.session_state:
    st.session_state.show_seasonal = False

if "show_monthly_spending" not in st.session_state:
    st.session_state.show_monthly_spending = False

if "show_category_revenue" not in st.session_state:
    st.session_state.show_category_revenue = False

def check_login(username, password):
    results = database.credentials_populator(username, password)
    if results:
        st.info("Invalid credentials, please create a new account")
        return False
    else: 
        return True
        
def login_page():
    with st.container(border=True):
        st.title("Login to DVD4U")

        username = st.text_input("Username:")
        password = st.text_input("Password:", type='password')

        # validates user input to check for SQL injections
        if database.user_input_verification(username):
            st.error("Invalid Input, please try again.")
            return

        # validates user input to check for SQL injections
        if database.user_input_verification(password):
                    st.error("Invalid Input, please try again.")
                    return

        if st.button("Login"):
            if check_login(username, password):
               st.session_state.logged_in = True
               st.session_state.username = username
               st.rerun()

def dashboard_page():
    st.title('Dashboard')
    st.divider()
    st.subheader('Welcome to your dashboard!')

    with st.container(border=True):
        st.write('These are your Account Details')
        database.customer_information(st.session_state.username)

    st.subheader('Here are your past rentals:')
    database.customer_rental_history()


    st.divider() 
    # query 3
    if st.button("View Monthly Customer Spending"):
            st.session_state.show_monthly_spending = True
        
    if st.session_state.show_monthly_spending:
        database.monthly_customer_spending()
    
    st.divider()

    if st.button("Click to see the highest rented seasonal films over the years"):
        st.session_state.show_seasonal = True

    if st.session_state.show_seasonal:
        database.seaonal_favorites()

    st.divider()
    
    # query 1
    if st.button("View Rentals in the Past 6 Months"):
        st.session_state.show_six_month = True
    
    if st.session_state.show_six_month:
        database.six_month_rentals()
    st.divider()    
    
    # query 4
    if st.button("View Top 5 Movies by Genre"):
            st.session_state.show_category_revenue = True
        
    if st.session_state.show_category_revenue:
            database.category_revenue()
    st.divider()
    

    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.show_seasonal = False
        st.rerun()


# Determines which page to display based on the log in state
if st.session_state.logged_in:
    dashboard_page()
else:
    login_page()
