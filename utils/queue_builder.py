from utils.database import get_supabase
import pandas as pd

# Priority Maps as per Nile Methodology (The "Discipline" of the Queue)
# Lower values represent higher priority in the arrival sequence
LEVEL_PRIO = {"100L": 1, "200L": 2, "300L": 3, "400L": 4, "PGD": 5, "MSC": 6}
CAT_PRIO = {"Core": 1, "Common": 2, "Elective": 3}

def build_queue():
    """
    Fetches all data from Supabase and constructs the prioritized
    scheduling queue representing the 'Arrivals' in the system.
    """
    supabase = get_supabase()
    
    # Perform a join query between sections and parent course details
    res = supabase.table("course_sections").select("*, courses(*)").execute()
    data = res.data if res.data else []
    
    queue = []
    for item in data:
        c = item['courses']
        
        # Calculate Priority Score (Discipline: Level -> Category -> Credits)
        # Score example: 100L Core (110) vs 400L Core (410)
        score = (LEVEL_PRIO.get(c['level'], 9) * 100) + \
                (CAT_PRIO.get(c['category'], 9) * 10) + \
                (4 - c.get('credit_units', 2))
        
        queue.append({
            "section_id": item['id'],
            "code": c['code'],
            "name": c['name'],
            "level": c['level'],
            "department": c['department'],
            "lecturer": item.get('lecturer_name', 'TBA'),
            "credit_units": c.get('credit_units', 2),
            "expected_students": item.get('expected_students', 50),
            "priority": score
        })
        
    # Sort the list so the simulation processes high-priority arrivals first
    return sorted(queue, key=lambda x: x['priority'])

def get_queue_summary(queue):
    """
    Provides top-level metrics for the simulation dashboard.
    """
    if not queue:
        return {"total": 0, "scheduled": 0}
    
    return {
        "total": len(queue),
        "scheduled": 0  # Initial state before simulation runs
    }