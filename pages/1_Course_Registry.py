# pages/1_Course_Registry.py
#
# MODULE 2 — COURSE REGISTRY
#
# Allows admin to add, view, edit and delete courses and their
# sections in the Supabase database.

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
    page_title="Course Registry | Timetable Engine",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Course Registry")
st.markdown(
    "Add, view, edit and delete courses for **Information Technology** "
    "and **Information Systems** departments."
)
st.markdown("---")

# ─── Constants ────────────────────────────────────────────────────────────────
DEPARTMENTS = ["Information Technology", "Information Systems"]
LEVELS      = ["100L", "200L", "300L", "400L", "PGD", "MSC"]
CATEGORIES  = ["Core", "Common", "Elective"]
SEMESTERS   = [1, 2]

# ─── Helper Functions ─────────────────────────────────────────────────────────
def load_courses():
    res = supabase.table("courses").select("*").order("code").execute()
    return pd.DataFrame(res.data) if res.data else pd.DataFrame()

def load_sections(course_id):
    res = supabase.table("course_sections").select("*").eq("course_id", course_id).order("section_number").execute()
    return pd.DataFrame(res.data) if res.data else pd.DataFrame()

# ─── UI TABS ──────────────────────────────────────────────────────────────────
tab_view, tab_add, tab_edit, tab_delete = st.tabs([
    "📋 View Courses", "➕ Add Course", "✏️ Edit Course", "🗑️ Delete Course"
])

# --- TAB 1: VIEW ---
with tab_view:
    df = load_courses()
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        st.markdown("### Course Sections")
        selected_code = st.selectbox("Select course to view sections", df['code'].tolist())
        c_id = df[df['code'] == selected_code]['id'].iloc[0]
        sec_df = load_sections(c_id)
        if not sec_df.empty:
            st.dataframe(sec_df[['section_number', 'expected_students', 'is_online', 'is_schedulable']], use_container_width=True)
        else:
            st.caption("No sections defined for this course.")
    else:
        st.info("No courses registered.")

# --- TAB 2: ADD ---
with tab_add:
    st.subheader("Register New Course & Sections")
    with st.form("add_course_form"):
        c1, c2 = st.columns(2)
        code = c1.text_input("Course Code (e.g., COS 101)")
        name = c2.text_input("Course Name")
        
        c3, c4, c5 = st.columns(3)
        dept = c3.selectbox("Department", DEPARTMENTS)
        lvl = c4.selectbox("Level", LEVELS)
        cat = c5.selectbox("Category", CATEGORIES)
        
        c6, c7 = st.columns(2)
        cu = c6.number_input("Credit Units", 1, 6, 2)
        sem = c7.selectbox("Semester", SEMESTERS)
        
        st.markdown("---")
        num_sec = st.number_input("Number of Sections to Create", 1, 10, 1)
        students = st.number_input("Expected Students per Section", 10, 500, 50)
        
        if st.form_submit_button("💾 Save Course & Sections"):
            if not code or not name:
                st.error("Code and Name are required.")
            else:
                # 1. Insert Course
                course_data = {
                    "code": code, "name": name, "department": dept,
                    "level": lvl, "category": cat, "credit_units": int(cu),
                    "semester": sem
                }
                c_res = supabase.table("courses").insert(course_data).execute()
                new_id = c_res.data[0]['id']
                
                # 2. Insert Sections
                sections = []
                for i in range(1, int(num_sec) + 1):
                    sections.append({
                        "course_id": new_id,
                        "section_number": i,
                        "expected_students": int(students),
                        "is_schedulable": True
                    })
                supabase.table("course_sections").insert(sections).execute()
                st.success(f"✅ {code} and {num_sec} sections registered.")
                st.rerun()

# --- TAB 3: EDIT ---
with tab_edit:
    df_edit = load_courses()
    if not df_edit.empty:
        edit_code = st.selectbox("Select course to modify", df_edit['code'].tolist(), key="edit_sel")
        course_row = df_edit[df_edit['code'] == edit_code].iloc[0]
        
        with st.form("edit_course_form"):
            new_name = st.text_input("Update Name", value=course_row['name'])
            new_cu = st.number_input("Update Credits", 1, 6, int(course_row['credit_units']))
            
            if st.form_submit_button("Update Course"):
                supabase.table("courses").update({
                    "name": new_name,
                    "credit_units": int(new_cu)
                }).eq("id", course_row['id']).execute()
                st.success("✅ Information updated.")
                st.rerun()

# --- TAB 4: DELETE ---
with tab_delete:
    df_del = load_courses()
    if not df_del.empty:
        del_code = st.selectbox("Select course to remove", df_del['code'].tolist(), key="del_sel")
        confirm = st.checkbox(f"Permanently delete {del_code} and ALL its sections?")
        
        if st.button("🗑️ Delete Course", disabled=not confirm, type="primary"):
            # Supabase handles cascading deletes if configured, otherwise delete sections first
            c_id = df_del[df_del['code'] == del_code]['id'].iloc[0]
            supabase.table("course_sections").delete().eq("course_id", c_id).execute()
            supabase.table("courses").delete().eq("id", c_id).execute()
            st.success("Course removed.")
            st.rerun()