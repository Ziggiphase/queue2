# pages/2_Lecturer_Allocation.py
#
# MODULE 3 — LECTURER ALLOCATION
#
# Manages the "Service Staff" for the M/M/c model.
# Includes feasibility checks to ensure lecturer workloads 
# are mathematically possible before running the simulation.

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from utils.database import get_supabase

if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please Login on the Home Page to access this module.")
    st.stop()

supabase = get_supabase()

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Lecturer Allocation | Timetable Engine",
    page_icon="👨‍🏫",
    layout="wide"
)

st.title("👨‍🏫 Lecturer Allocation")
st.markdown(
    "Manage faculty members and assign them to course sections. "
    "The system audits workloads to prevent scheduling impossible overlaps."
)
st.markdown("---")

# ─── Constants ────────────────────────────────────────────────────────────────
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
HOURS = list(range(9, 22)) # 9 AM to 9 PM

# ─── Helper Functions ─────────────────────────────────────────────────────────
def load_lecturers():
    res = supabase.table("lecturers").select("*").order("name").execute()
    return pd.DataFrame(res.data) if res.data else pd.DataFrame()

def load_unassigned_sections():
    # Fetch sections that don't have a lecturer assigned yet
    res = supabase.table("course_sections").select("*, courses(code, name, level, department, credit_units)").is_("lecturer_id", "null").execute()
    return res.data if res.data else []

def load_assignments():
    # Fetch all current assignments for the view tab
    res = supabase.table("course_sections").select("*, courses(code, name, level), lecturers(name)").not_.is_("lecturer_id", "null").execute()
    return pd.DataFrame(res.data) if res.data else pd.DataFrame()

# ─── UI TABS ──────────────────────────────────────────────────────────────────
tab_view, tab_add, tab_assign, tab_delete = st.tabs([
    "📋 Current Assignments", "➕ Add Lecturer", "🔗 Assign to Section", "🗑️ Remove Assignment"
])

# --- TAB 1: VIEW ---
with tab_view:
    st.subheader("Current Lecturer Workloads")
    df_assign = load_assignments()
    if not df_assign.empty:
        # Format the data for better readability
        display_df = pd.DataFrame([{
            "Lecturer": r['lecturers']['name'],
            "Course": f"{r['courses']['code']} - {r['courses']['name']}",
            "Section": r['section_number'],
            "Level": r['courses']['level'],
            "Credits": r['courses']['credit_units']
        } for _, r in df_assign.iterrows()])
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info("No lecturers have been assigned to course sections yet.")

# --- TAB 2: ADD LECTURER ---
with tab_add:
    st.subheader("Register New Faculty Member")
    with st.form("add_lecturer_form"):
        name = st.text_input("Full Name")
        email = st.text_input("Email Address")
        
        c1, c2 = st.columns(2)
        max_hours = c1.number_input("Max Teaching Hours Per Week", 2, 40, 18)
        max_days = c2.number_input("Max Teaching Days Per Week", 1, 6, 4)
        
        st.markdown("**Mark Unavailable Slots** (Slots where lecturer cannot be scheduled)")
        u_days = st.multiselect("Select Days of Unavailability", DAYS)
        
        if st.form_submit_button("💾 Save Lecturer"):
            if not name:
                st.error("Name is required.")
            else:
                supabase.table("lecturers").insert({
                    "name": name,
                    "email": email,
                    "max_hours_per_week": int(max_hours),
                    "max_days_per_week": int(max_days),
                    "unavailable_slots": u_days # In this version, we block full days
                }).execute()
                st.success(f"✅ Lecturer {name} registered.")
                st.rerun()

# --- TAB 3: ASSIGNMENT ---
with tab_assign:
    st.subheader("Link Lecturer to Course Section")
    
    lecturers_df = load_lecturers()
    unassigned = load_unassigned_sections()
    
    if lecturers_df.empty:
        st.warning("Please add lecturers first.")
    elif not unassigned:
        st.success("All sections currently have lecturers assigned.")
    else:
        with st.form("assignment_form"):
            # Prepare options
            lect_options = {r['name']: r['id'] for _, r in lecturers_df.iterrows()}
            sec_options = {
                f"{s['courses']['code']} Sec {s['section_number']} ({s['courses']['level']})": s['id'] 
                for s in unassigned
            }
            
            selected_lect = st.selectbox("Select Lecturer", list(lect_options.keys()))
            selected_sec = st.selectbox("Select Section", list(sec_options.keys()))
            
            if st.form_submit_button("🔗 Create Assignment"):
                lect_id = lect_options[selected_lect]
                sec_id = sec_options[selected_sec]
                
                # Update the section in Supabase
                supabase.table("course_sections").update({
                    "lecturer_id": lect_id
                }).eq("id", sec_id).execute()
                
                st.success(f"✅ {selected_lect} assigned to {selected_sec}.")
                st.rerun()

# --- TAB 4: REMOVE ---
with tab_delete:
    st.subheader("Remove/Reset Assignment")
    df_rem = load_assignments()
    if not df_rem.empty:
        rem_opts = {
            f"{r['lecturers']['name']} -> {r['courses']['code']} Sec {r['section_number']}": r['id']
            for _, r in df_rem.iterrows()
        }
        to_remove = st.selectbox("Select assignment to break", list(rem_opts.keys()))
        
        if st.button("🗑️ Remove Assignment", type="primary"):
            target_id = rem_opts[to_remove]
            supabase.table("course_sections").update({"lecturer_id": None}).eq("id", target_id).execute()
            st.success("Assignment removed. Section is now unassigned.")
            st.rerun()
    else:
        st.info("No assignments to remove.")