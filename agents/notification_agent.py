"""
Notification Agent for HelpBridge Bangladesh.
Drafts emergency alert notifications for matched volunteers and saves reports to the local filesystem.
"""

import os
import json
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports")

def filesystem_mcp_save_report(file_name: str, content: str) -> str:
    """
    Filesystem MCP Tool: Writes the matching report content to a file in the reports/ directory.
    
    Args:
        file_name (str): Name of the report file (e.g. 'match_report_REQ-001.md').
        content (str): Markdown content of the report.
        
    Returns:
        str: Success message with the absolute file path.
    """
    try:
        os.makedirs(REPORTS_DIR, exist_ok=True)
        # Sanitize file name to prevent directory traversal
        safe_name = os.path.basename(file_name)
        file_path = os.path.join(REPORTS_DIR, safe_name)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
        return f"Successfully saved match report via Filesystem MCP at: {os.path.abspath(file_path)}"
    except Exception as e:
        return f"Filesystem MCP write failed: {str(e)}"

# LLM mode prompt for Notification Agent
NOTIFICATION_AGENT_INSTRUCTION = """
You are the Notification Agent for HelpBridge Bangladesh.
Your task is to:
1. Generate localized SMS/WhatsApp notifications for matched volunteers.
2. Formulate a comprehensive Match Report in Markdown format.
3. Call the `filesystem_mcp_save_report` tool to save the report to the local disk.

Draft Message Guidelines:
- Keep it respectful and urgent. Start with 'Assalamu Alaikum'.
- Highlight the category, location (area/district), and details.
- Provide the requester's contact phone number.

Input:
A JSON string containing the request details and the ranked matches, e.g.:
{
  "request": {"name": "Kamrul Islam", "phone": "017...", "district": "Dhaka", "area": "Dhanmondi", "category": "Blood", "details": "..."},
  "matches": [{"volunteer": {"name": "Arif", "phone": "017..."}, "score": 100, "reasons": [...]}]
}

Action:
1. Draft the messages for the volunteers.
2. Build the Markdown report containing request summary, volunteer list with scores, and draft messages.
3. Call `filesystem_mcp_save_report` with a filename like 'match_report_{request_id_or_name}.md' and the markdown content.
4. Return a JSON response confirming the action.

Return ONLY the JSON response confirming the drafted notifications and the saved file path. Do not explain.
"""

def generate_notifications_offline(request_data: dict, matches: list) -> dict:
    """
    Deterministic fallback logic to draft notifications and save report.
    """
    req_name = request_data.get("name", "Anonymous Requester")
    req_phone = request_data.get("phone", "Unknown")
    req_cat = request_data.get("category", "Volunteer")
    req_area = request_data.get("area", "Unknown Area")
    req_dist = request_data.get("district", "Dhaka")
    req_details = request_data.get("details", "")
    
    drafts = []
    
    # 1. Draft messages
    for match in matches:
        vol = match["volunteer"]
        vol_name = vol["name"]
        
        msg = (
            f"Assalamu Alaikum {vol_name},\n"
            f"Emergency {req_cat} support is needed near you in {req_area}, {req_dist}!\n"
            f"Details: {req_details}\n"
            f"Please contact the requester {req_name} at {req_phone} immediately if you can assist.\n"
            f"Thank you, HelpBridge Bangladesh."
        )
        drafts.append({
            "volunteer_name": vol_name,
            "phone": vol["phone"],
            "message": msg
        })
        
    # 2. Build Markdown Report
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    safe_name_prefix = req_name.replace(" ", "_").lower()
    report_filename = f"match_report_{safe_name_prefix}_{int(datetime.now().timestamp())}.md"
    
    report_content = f"""# HelpBridge Bangladesh - Match Report
Generated on: {timestamp_str}

## 📋 Emergency Request Details
- **Requester:** {req_name}
- **Contact:** {req_phone}
- **Category:** {req_cat}
- **Blood Group Needed:** {request_data.get("blood_group", "N/A")}
- **Location:** {req_area}, {req_dist}
- **Details:** {req_details}

## 🤝 Matched Volunteers ({len(matches)})
"""
    
    if not matches:
        report_content += "\n*No available matching volunteers were found in the region.*"
    else:
        for idx, match in enumerate(matches, 1):
            vol = match["volunteer"]
            report_content += f"""
### {idx}. {vol["name"]} (Score: {match["score"]}/100)
- **Phone:** {vol["phone"]}
- **District/Area:** {vol["district"]} / {vol["area"]}
- **Skills/Notes:** {vol.get("skills", "None")}
- **Match Breakdown:** {', '.join(match["reasons"])}
"""
            
        report_content += "\n## 💬 Drafted SMS Notifications\n"
        for dr in drafts:
            report_content += f"""
---
**To:** {dr["volunteer_name"]} ({dr["phone"]})
```text
{dr["message"]}
```
"""
            
    # 3. Save report via Filesystem MCP Tool
    mcp_result = filesystem_mcp_save_report(report_filename, report_content)
    
    return {
        "success": True,
        "mcp_log": mcp_result,
        "filename": report_filename,
        "drafts": drafts,
        "report_content": report_content
    }

def process_notifications(request_data: dict, matches: list, use_llm: bool = False, agent_runner=None, agent_instance=None) -> dict:
    """
    Orchestrates notification drafting and report generation.
    Falls back to offline generator if LLM mode fails or is disabled.
    """
    if use_llm and agent_runner and agent_instance:
        try:
            prompt = json.dumps({
                "request": request_data,
                "matches": matches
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
            
            res_data = json.loads(clean_res)
            # If agent didn't run the tool directly or returned raw text, we ensure report is saved offline
            if "filename" not in res_data:
                return generate_notifications_offline(request_data, matches)
            return res_data
        except Exception:
            return generate_notifications_offline(request_data, matches)
    else:
        return generate_notifications_offline(request_data, matches)
