"""
Match Agent for HelpBridge Bangladesh.
Ranks matching volunteers for a help request using the custom Matching Skill.
"""

import json
from skills.matching_skill import find_matches

# LLM mode prompt for Match Agent
MATCH_AGENT_INSTRUCTION = """
You are the Match Agent for HelpBridge Bangladesh.
Your task is to rank volunteers for a specific help request based on category alignment, location proximity, and blood group compatibility.
You have access to the `find_matches_tool` tool.

Input:
A JSON string containing the request and a list of volunteers, e.g.:
{
  "request": {"category": "Blood", "district": "Dhaka", "area": "Dhanmondi", "blood_group": "O+"},
  "volunteers": [...]
}

Action:
Call `find_matches_tool` passing the request and volunteers list.
Return the ranked list of matches in JSON format (highest score first).

Return ONLY the JSON list of ranked matches. Do not explain.
"""

def find_matches_tool(request_json: str, volunteers_json: str) -> list:
    """
    Tool: Computes proximity and compatibility scores to rank volunteers.
    
    Args:
        request_json (str): Request data in JSON string format.
        volunteers_json (str): List of volunteers in JSON string format.
        
    Returns:
        list: Sorted list of match reports.
    """
    try:
        req = json.loads(request_json)
        vols = json.loads(volunteers_json)
        return find_matches(req, vols)
    except Exception as e:
        return [{"error": f"Error running matching tool: {str(e)}"}]

def rank_matches(request_data: dict, volunteers_list: list, use_llm: bool = False, agent_runner=None, agent_instance=None) -> list:
    """
    Orchestrates the matching and ranking.
    In fallback mode, runs find_matches directly.
    In LLM mode, invokes the Match Agent.
    """
    if not volunteers_list:
        return []
        
    if use_llm and agent_runner and agent_instance:
        try:
            prompt = json.dumps({
                "request": request_data,
                "volunteers": volunteers_list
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
            return find_matches(request_data, volunteers_list)
    else:
        return find_matches(request_data, volunteers_list)
