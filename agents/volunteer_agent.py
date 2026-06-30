"""
Volunteer Agent for HelpBridge Bangladesh.
Manages volunteer profiles, reads/writes data/volunteers.json, and retrieves matching candidates.
"""

import json
import os

VOLUNTEERS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "volunteers.json")

def load_volunteers() -> list:
    """
    Loads all volunteer records from the local JSON database.
    """
    if not os.path.exists(VOLUNTEERS_FILE):
        return []
    try:
        with open(VOLUNTEERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def save_volunteers(volunteers: list) -> bool:
    """
    Saves volunteer list to the local JSON database.
    """
    try:
        os.makedirs(os.path.dirname(VOLUNTEERS_FILE), exist_ok=True)
        with open(VOLUNTEERS_FILE, 'w', encoding='utf-8') as f:
            json.dump(volunteers, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False

def add_volunteer(volunteer_data: dict) -> bool:
    """
    Adds a new volunteer to the database.
    """
    volunteers = load_volunteers()
    
    # Generate unique ID
    existing_ids = [v.get("id", "VOL-000") for v in volunteers]
    max_num = 0
    for eid in existing_ids:
        try:
            num = int(eid.split("-")[1])
            if num > max_num:
                max_num = num
        except Exception:
            pass
    new_id = f"VOL-{max_num + 1:03d}"
    volunteer_data["id"] = new_id
    
    volunteers.append(volunteer_data)
    return save_volunteers(volunteers)

def get_available_volunteers(category: str, district: str) -> list:
    """
    Tool: Queries the offline database to find volunteers in a specific district 
    who are available and support the requested help category.
    
    Args:
        category (str): The help category (Food, Blood, Medicine, Shelter, Volunteer).
        district (str): The district in Bangladesh (e.g. Dhaka, Chittagong, etc.).
        
    Returns:
        list: A list of available matching volunteers.
    """
    volunteers = load_volunteers()
    category = category.strip().lower()
    district = district.strip().lower()
    
    results = []
    for vol in volunteers:
        # Check availability
        if vol.get("availability") != "Available":
            continue
            
        # Check district match
        if vol.get("district", "").strip().lower() != district:
            continue
            
        # Check category match (partial string match to handle variations like "First Aid Volunteer" vs "Volunteer")
        vol_categories = [c.strip().lower() for c in vol.get("categories", [])]
        cat_match = False
        for vc in vol_categories:
            if category in vc or vc in category:
                cat_match = True
                break
                
        if cat_match:
            results.append(vol)
            
    return results

# LLM mode prompt for Volunteer Agent
VOLUNTEER_AGENT_INSTRUCTION = """
You are the Volunteer Agent for HelpBridge Bangladesh.
Your task is to fetch available volunteers for a specific request.
You have access to the `get_available_volunteers` tool.

Input:
A JSON string representing a verified request, e.g.:
{"category": "Blood", "district": "Dhaka", "area": "Dhanmondi", "blood_group": "O+"}

Action:
Call `get_available_volunteers` using the request's 'category' and 'district'.
Return the list of matching volunteers in JSON format.

Return ONLY the JSON list of matching volunteers. Do not explain.
"""

def query_volunteers(request_data: dict, use_llm: bool = False, agent_runner=None, agent_instance=None) -> list:
    """
    Orchestrates the volunteer querying.
    In fallback mode, directly runs python code.
    In LLM mode, uses the ADK agent with the tools list.
    """
    category = request_data.get("category", "Volunteer")
    district = request_data.get("district", "Dhaka")
    
    if use_llm and agent_runner and agent_instance:
        try:
            # We construct a prompt and run it. The Agent is equipped with the get_available_volunteers tool.
            prompt = json.dumps({
                "category": category,
                "district": district
            })
            from agents.utils import run_agent_with_adk
            response = run_agent_with_adk(agent_instance, prompt)
            # Parse response
            clean_res = response.strip()
            if clean_res.startswith("```json"):
                clean_res = clean_res.replace("```json", "", 1)
            if clean_res.endswith("```"):
                clean_res = clean_res[:-3]
            clean_res = clean_res.strip()
            
            return json.loads(clean_res)
        except Exception:
            return get_available_volunteers(category, district)
    else:
        return get_available_volunteers(category, district)
