import streamlit as st
import database

st.set_page_config(page_title="Final Project", layout="wide")
st.title("DVD4U", icon=":material/movie:", text_alignment="left")
login_container = st.empty()
global username
global password

def check_login(username, password):
    results = database.credentials_populator(username, password)
    if results:
        st.info("Invalid credentials, please create a new account")
        return False
    else: 
        return True
        
def login_page():
    with login_container.container(border=True):
        st.title("Login to DVD4U")

        global username 
        username = st.text_input("Username:")
        
        global password
        password = st.text_input("Password:", type='password')


        if st.button("Login"):
            if check_login(username,password):
                st.success("Logged in successfully!")
                return True
            else:
                return False
                

def dashboard_page():
    st.title('Dashboard')
    st.divider()
    st.subheader('Welcome to your dashboard!')
    with st.container(border=True):
        st.write('These are your Account Details')
        database.customer_information(username)





if login_page():
    login_container.empty()
    dashboard_page()
