from supabase import create_client
import streamlit as st

@st.cache_resource
def get_supabase():
    """Initialises connection to Supabase cloud database."""
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
        return create_client(url, key)
    except KeyError:
        st.error("Secrets not configured. Ensure .streamlit/secrets.toml exists.")
        st.stop()