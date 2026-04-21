import streamlit as st
from utils.database import get_supabase

def sign_up(email, password, full_name):
    supabase = get_supabase()
    try:
        res = supabase.auth.sign_up({
            "email": email,
            "password": password,
            "options": {"data": {"full_name": full_name}}
        })
        return res, None
    except Exception as e:
        return None, str(e)

def sign_in(email, password):
    supabase = get_supabase()
    try:
        res = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        return res, None
    except Exception as e:
        return None, str(e)

def sign_out():
    supabase = get_supabase()
    supabase.auth.sign_out()
    if "user" in st.session_state:
        del st.session_state["user"]
    st.rerun()

def get_current_user():
    supabase = get_supabase()
    return supabase.auth.get_user()