# pages/3_Simulation.py
#
# MODULE 7 — SIMULATION RUNNER (WITH MERGED EXCEL EXPORT)
#
# This page triggers the SimPy discrete-event engine via the queue_builder.
# It includes the specialized Excel exporter that merges cells for 
# course blocks (e.g., 3-hour classes appear as one box).

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
import io
import time
from utils.database import get_supabase
from utils.queue_builder import build_queue
from utils.simulation_engine import run_simulation


if "user" not in st.session_state or st.session_state.user is None:
    st.warning("Please Login on the Home Page to access this module.")
    st.stop()

st.set_page_config(
    page_title="Simulation | Timetable Engine",
    page_icon="⚙️",
    layout="wide"
)

supabase = get_supabase()

# ─── PROFESSSIONAL EXCEL EXPORTER (BLOCK-MERGE LOGIC) ──────────────────────────
def get_merged_excel(df):
    """
    Generates a professional Excel workbook where:
    1. Multi-hour classes are merged into single blocks.
    2. Weekly Grid is on the left, Allocation list is on the right.
    3. Each academic level has its own worksheet.
    """
    output = io.BytesIO()
    DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    NAVY = "#1e3a8a"
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        workbook = writer.book
        
        # Formatting
        title_fmt = workbook.add_format({
            'bold': True, 'bg_color': NAVY, 'font_color': 'white', 
            'border': 1, 'align': 'center', 'valign': 'vcenter'
        })
        cell_fmt = workbook.add_format({
            'border': 1, 'align': 'center', 'valign': 'vcenter', 
            'text_wrap': True, 'font_size': 9
        })
        header_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#f1f5f9', 'border': 1, 
            'align': 'center'
        })

        day_to_col = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5}

        # Create a sheet for every academic level present in the results
        for lvl in sorted(df['level'].unique()):
            sub = df[df['level'] == lvl]
            sheet_name = lvl.replace("-", " ")
            ws = workbook.add_worksheet(sheet_name)
            
            # Write Table Headers
            ws.merge_range('A1:F2', f"NILE UNIVERSITY - {lvl} TIMETABLE", title_fmt)
            ws.merge_range('I1:M2', "COURSE ALLOCATION LIST", title_fmt)
            
            # Write Day and Time Labels
            for i, d in enumerate(DAYS): 
                ws.write(3, i+1, d, header_fmt)
            for h in range(9, 21): # 9am to 9pm
                ws.write(h-5, 0, f"{h:02d}:00 - {(h+1):02d}:00", header_fmt)

            # Draw Merged Blocks in the Grid
            for _, r in sub.iterrows():
                if r['status'] == 'SCHEDULED':
                    col = day_to_col.get(r['day'])
                    if not col: continue
                    
                    # Convert start/end hours to Excel row indices
                    s_row = int(r['start_time']) - 5
                    e_row = int(r['end_time']) - 6
                    
                    content = f"{r['code']}\n{r['room_name']}\n{r['lecturer']}"
                    
                    if s_row == e_row:
                        ws.write(s_row, col, content, cell_fmt)
                    else:
                        ws.merge_range(s_row, col, e_row, col, content, cell_fmt)

            # Write static Allocation Table on the right (Column I onwards)
            alloc_cols = ['code', 'name', 'lecturer', 'credit_units']
            alloc_data = sub[alloc_cols].drop_duplicates()
            alloc_data.to_excel(writer, sheet_name=sheet_name, startrow=3, startcol=8, index=False)
            
            # Column Width Adjustments
            ws.set_column('A:A', 15)
            ws.set_column('B:F', 22)
            ws.set_column('I:M', 20)
            
    return output.getvalue()


# ─── UI PAGE CONTENT ─────────────────────────────────────────────────────────
st.title("⚙️ Timetable Simulation")
st.markdown(
    "Execute the **M/M/c Stochastic Model** to solve academic resource bottlenecks. "
    "The engine uses SimPy to process the arrival queue and allocate lecture halls."
)
st.markdown("---")

# Simulation Trigger
if st.button("🚀 Execute Simulation Engine", use_container_width=True):
    with st.spinner("Building arrival queue and resolving resource conflicts..."):
        # 1. Fetch and prioritize data
        queue = build_queue()
        
        # 2. Run the SimPy engine
        sim_output = run_simulation(queue)
        
        # 3. Store results in session state for viewing/exporting
        st.session_state["results_df"] = pd.DataFrame(sim_output["results"])
        st.balloons()
        st.success(f"Successfully scheduled {sim_output['total_scheduled']} course sections.")

# Results and Export Section
if "results_df" in st.session_state:
    df = st.session_state["results_df"]
    
    tab_view, tab_export = st.tabs(["🗓️ View Scheduling Grid", "📥 Professional Export"])
    
    with tab_view:
        lvl_sel = st.selectbox("Select Academic Level", sorted(df['level'].unique()))
        st.dataframe(df[df['level'] == lvl_sel], use_container_width=True, hide_index=True)
        
    with tab_export:
        st.info(
            "The generated Excel file contains the Weekly Grid (with merged time blocks) "
            "and the formal Course Allocation list for the Registrar."
        )
        
        excel_bin = get_merged_excel(df)
        
        st.download_button(
            label="📥 Download Master Timetable (Excel)",
            data=excel_bin,
            file_name=f"Nile_Master_Timetable_{int(time.time())}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )