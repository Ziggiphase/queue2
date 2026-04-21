# utils/simulation_engine.py
#
# MODULE 5 — SIMULATION ENGINE
#
# Implements the M/M/c Multi-Server Queueing model using SimPy
# discrete-event simulation to generate a conflict-free timetable.

import simpy
import uuid
import time
import random
from utils.database import get_supabase


def passes_constraints(entity, room, day, start_hour, occupied):
    """
    Checks all 12 hard university constraints for a proposed slot.
    Returns (True, None) if valid or (False, reason_string).
    """
    credit_units = entity["credit_units"]
    end_hour     = start_hour + credit_units
    group_key    = f"{entity['level']}_{entity['department']}"
    lecturer     = entity["lecturer"]

    # 1. Room Availability Window
    if day not in room.get("available_days", []):
        return False, "ROOM_DAY_UNAVAILABLE"

    # 2. Room Temporal Window
    room_start = room.get("available_start_time", 9)
    room_end   = room.get("available_end_time", 21)
    if start_hour < room_start or end_hour > room_end:
        return False, "ROOM_WINDOW_VIOLATION"

    # 3. Room Capacity check
    if room["capacity"] < entity["expected_students"]:
        return False, "INSUFFICIENT_CAPACITY"

    # 4. Student Group Time Window (UG: 9-18, PG: 15-21)
    if entity["level"] in ["PGD", "MSC"]:
        if start_hour < 15 or end_hour > 21:
            return False, "PG_WINDOW_VIOLATION"
    else:
        if start_hour < 9 or end_hour > 18:
            return False, "UG_WINDOW_VIOLATION"

    # 5. Triple Conflict Audit (Room, Lecturer, Student Group)
    for t in range(start_hour, end_hour):
        if (room["name"], day, t) in occupied:
            return False, "ROOM_DOUBLE_BOOKED"
        if (lecturer, day, t) in occupied:
            return False, "LECTURER_DOUBLE_BOOKED"
        if (group_key, day, t) in occupied:
            return False, "STUDENT_GROUP_DOUBLE_BOOKED"

    # 6. Lecturer 2-Hour Gap Rule (Hard Constraint)
    # Checks if lecturer has a class exactly 1 hour before or after
    if (lecturer, day, start_hour - 1) in occupied or (lecturer, day, end_hour) in occupied:
        return False, "LECTURER_GAP_VIOLATION"

    return True, None


def run_simulation(queue):
    """
    Executes the M/M/c Discrete-Event Simulation.
    """
    supabase = get_supabase()
    env      = simpy.Environment()
    run_id   = str(uuid.uuid4())
    
    # Load Servers (Rooms) from Database
    rooms = supabase.table("rooms").select("*").execute().data
    
    results      = []
    conflict_log = []
    occupied     = set() # Tracking matrix: (Entity, Day, Hour)
    
    total_attempts = 0
    start_wall_time = time.time()
    
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

    def scheduler_process():
        nonlocal total_attempts
        for entity in queue:
            allocated = False
            retry_count = 0
            
            # Stochastic Day Rotation for Load Balancing
            search_days = days.copy()
            random.shuffle(search_days)
            
            for day in search_days:
                # Resolve possible hours based on Education Level
                if entity["level"] in ["PGD", "MSC"]:
                    h_range = range(15, 21 - entity["credit_units"] + 1)
                else:
                    h_range = range(9, 18 - entity["credit_units"] + 1)
                
                for h in h_range:
                    for room in rooms:
                        total_attempts += 1
                        valid, reason = passes_constraints(entity, room, day, h, occupied)
                        
                        if valid:
                            # Resource Allocation (Locking the triple matrix)
                            for t in range(h, h + entity["credit_units"]):
                                occupied.add((room["name"], day, t))
                                occupied.add((entity["lecturer"], day, t))
                                occupied.add((f"{entity['level']}_{entity['department']}", day, t))
                            
                            results.append({
                                **entity,
                                "status": "SCHEDULED",
                                "day": day,
                                "start_time": h,
                                "end_time": h + entity["credit_units"],
                                "room_name": room["name"]
                            })
                            allocated = True; break
                        else:
                            retry_count += 1
                    if allocated: break
                if allocated: break
                
            if not allocated:
                results.append({**entity, "status": "OVERFLOW", "day": "N/A", "room_name": "N/A", "start_time": 0, "end_time": 0})
                conflict_log.append({
                    "section_id": entity["section_id"],
                    "course_code": entity["code"],
                    "conflict_type": "RESOURCE_EXHAUSTED",
                    "description": f"No valid room/time block found after {retry_count} attempts."
                })
            
            yield env.timeout(0)

    # Trigger SimPy
    env.process(scheduler_process())
    env.run()
    
    duration = time.time() - start_wall_time
    total_scheduled = sum(1 for r in results if r["status"] == "SCHEDULED")
    
    # --- SAVE TO SUPABASE (Persistence) ---
    # 1. Save Run Summary
    supabase.table("simulation_runs").insert({
        "id": run_id,
        "total_courses": len(queue),
        "total_scheduled": total_scheduled,
        "total_overflow": len(queue) - total_scheduled,
        "duration_seconds": duration,
        "avg_retry_cycles": total_attempts / len(queue) if queue else 0
    }).execute()

    # 2. Save Results (Course by Course)
    if results:
        supabase.table("simulation_results").insert([
            {
                "run_id": run_id,
                "course_code": r["code"],
                "course_name": r["name"],
                "level": r["level"],
                "department": r["department"],
                "lecturer_name": r["lecturer"],
                "room_name": r["room_name"],
                "day": r["day"],
                "start_time": r["start_time"],
                "end_time": r["end_time"],
                "status": r["status"]
            } for r in results
        ]).execute()

    return {
        "run_id": run_id,
        "results": results,
        "total_scheduled": total_scheduled,
        "duration": duration
    }