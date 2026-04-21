# pages/0_Room_Management.py
#
# MODULE 1 — ROOM MANAGEMENT
#
# Allows admin to manage lecture rooms (the "Servers" in the M/M/c model).
# Each room has a capacity and specific availability windows.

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

st.set_page_config(
    page_title="Room Management | Timetable Engine",
    page_icon="🏢",
    layout="wide"
)

st.title("🏢 Room Management")
st.markdown(
    "Manage lecture rooms available for timetable scheduling. "
    "Each room is a **server** in the M/M/c queueing model."
)
st.markdown("---")

# ─── Constants ────────────────────────────────────────────────────────────────
ALL_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
BUILDINGS = ["Congo", "Ubangi", "Niger", "Other"]

# ─── Helper Functions ─────────────────────────────────────────────────────────
def load_rooms():
    res = supabase.table("rooms").select("*").order("name").execute()
    return pd.DataFrame(res.data) if res.data else pd.DataFrame()

def get_room_usage(room_name):
    """Checks if the room was used in any scheduled results."""
    res = supabase.table("simulation_results").select("id").eq("room_name", room_name).execute()
    return len(res.data)

# ─── UI TABS ──────────────────────────────────────────────────────────────────
tab_view, tab_add, tab_edit, tab_delete = st.tabs([
    "📋 View Rooms", "➕ Add Room", "✏️ Edit Room", "🗑️ Delete Room"
])

# --- TAB 1: VIEW ---
with tab_view:
    df = load_rooms()
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No rooms registered in the database.")

# --- TAB 2: ADD ---
with tab_add:
    with st.form("add_room_form"):
        st.subheader("Register New Hall")
        col1, col2 = st.columns(2)
        name = col1.text_input("Room Name (e.g., E026)")
        building = col2.selectbox("Building", BUILDINGS)
        
        cap = col1.number_input("Seating Capacity", min_value=1, value=60)
        days = st.multiselect("Available Days", ALL_DAYS, default=ALL_DAYS[:5])
        
        c3, c4 = st.columns(2)
        start_t = c3.number_input("Opening Hour (24h)", 7, 20, 9)
        end_t = c4.number_input("Closing Hour (24h)", 8, 22, 18)
        
        if st.form_submit_button("💾 Save Room to Database", use_container_width=True):
            if not name:
                st.error("Room name is required.")
            else:
                data = {
                    "name": name,
                    "building": building,
                    "capacity": int(cap),
                    "available_days": days,
                    "available_start_time": int(start_t),
                    "available_end_time": int(end_t)
                }
                supabase.table("rooms").insert(data).execute()
                st.success(f"✅ {name} added as a service node.")
                st.rerun()

# --- TAB 3: EDIT ---
with tab_edit:
    df_edit = load_rooms()
    if df_edit.empty:
        st.info("No rooms to edit.")
    else:
        room_list = df_edit['name'].tolist()
        selected_room = st.selectbox("Select room to modify", room_list)
        room_data = df_edit[df_edit['name'] == selected_room].iloc[0]
        
        with st.form("edit_room_form"):
            new_cap = st.number_input("Update Capacity", value=int(room_data['capacity']))
            new_days = st.multiselect("Update Available Days", ALL_DAYS, default=room_data['available_days'])
            
            if st.form_submit_button("Update Room Details"):
                supabase.table("rooms").update({
                    "capacity": int(new_cap),
                    "available_days": new_days
                }).eq("name", selected_room).execute()
                st.success("✅ Changes synchronized.")
                st.rerun()

# --- TAB 4: DELETE ---
with tab_delete:
    df_del = load_rooms()
    if not df_del.empty:
        room_to_del = st.selectbox("Select room to remove", df_del['name'].tolist(), key="del")
        
        usage = get_room_usage(room_to_del)
        if usage > 0:
            st.warning(f"⚠️ This room has {usage} historical scheduled sessions.")
            
        confirm = st.checkbox(f"I confirm I want to permanently delete {room_to_del}")
        if st.button("🗑️ Delete Room", disabled=not confirm, type="primary"):
            supabase.table("rooms").delete().eq("name", room_to_del).execute()
            st.success("Room removed from infrastructure.")
            st.rerun()