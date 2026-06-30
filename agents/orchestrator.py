"""
Agent Orchestrator for HelpBridge Bangladesh.
Integrates and runs the 4-agent pipeline sequentially, yielding logs for UI visualization.
"""

import os
import json
import traceback

# Import agent functions
from agents.request_agent import parse_request, REQUEST_AGENT_INSTRUCTION
from agents.volunteer_agent import query_volunteers, VOLUNTEER_AGENT_INSTRUCTION, get_available_volunteers
from agents.match_agent import rank_matches, MATCH_AGENT_INSTRUCTION, find_matches_tool
from agents.notification_agent import process_notifications, NOTIFICATION_AGENT_INSTRUCTION, filesystem_mcp_save_report

# Try importing ADK
HAS_ADK = False
try:
    from google.adk.agents.llm_agent import Agent
    from google.adk.runners.in_memory_runner import InMemoryRunner
    HAS_ADK = True
except ImportError:
    # Try importing from alternate ADK locations if namespaces vary
    try:
        from google.adk import Agent, InMemoryRunner
        HAS_ADK = True
    except ImportError:
        pass

def get_sdk_status() -> dict:
    """
    Returns the status of the Google ADK and API Keys.
    """
    api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    return {
        "has_adk_installed": HAS_ADK,
        "has_api_key": bool(api_key),
        "llm_ready": HAS_ADK and bool(api_key)
    }

def run_multi_agent_pipeline(user_prompt: str, use_llm: bool = False, api_key: str = None):
    """
    Executes the 4-agent matching pipeline.
    Yields step dictionaries with status, input, output, and logs to allow live updates in Streamlit.
    
    Args:
        user_prompt (str): Natural language help request.
        use_llm (bool): Flag to run ADK LLM mode or fallback offline mode.
        api_key (str): Optional Google API key to set dynamically.
    """
    # Set API Key in environment if provided
    if api_key:
        os.environ["GOOGLE_API_KEY"] = api_key
        os.environ["GEMINI_API_KEY"] = api_key
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "0"
        
    status = get_sdk_status()
    actual_llm_mode = use_llm and status["llm_ready"]
    
    # Initialize ADK components if running in LLM mode
    runner = None
    request_agent_inst = None
    volunteer_agent_inst = None
    match_agent_inst = None
    notification_agent_inst = None
    
    if actual_llm_mode:
        try:
            # Dynamically instantiate Google ADK Agents
            runner = InMemoryRunner()
            
            # 1. Request Agent: Parses raw prompt into JSON parameters
            request_agent_inst = Agent(
                name="request_agent",
                model="gemini-2.0-flash",
                instruction=REQUEST_AGENT_INSTRUCTION
            )
            
            # 2. Volunteer Agent: Integrates get_available_volunteers as a tool
            volunteer_agent_inst = Agent(
                name="volunteer_agent",
                model="gemini-2.0-flash",
                instruction=VOLUNTEER_AGENT_INSTRUCTION,
                tools=[get_available_volunteers]
            )
            
            # 3. Match Agent: Integrates find_matches_tool as a tool
            match_agent_inst = Agent(
                name="match_agent",
                model="gemini-2.0-flash",
                instruction=MATCH_AGENT_INSTRUCTION,
                tools=[find_matches_tool]
            )
            
            # 4. Notification Agent: Integrates filesystem_mcp_save_report as a tool
            notification_agent_inst = Agent(
                name="notification_agent",
                model="gemini-2.0-flash",
                instruction=NOTIFICATION_AGENT_INSTRUCTION,
                tools=[filesystem_mcp_save_report]
            )
            
        except Exception as e:
            actual_llm_mode = False
            yield {
                "step": "Init Error",
                "agent": "System Orchestrator",
                "status": "warning",
                "message": f"Failed to initialize Google ADK: {str(e)}. Defaulting to high-performance local simulation.",
                "data": {"trace": traceback.format_exc()}
            }
            
    mode_label = "Google ADK (LLM: Gemini-2.0-Flash)" if actual_llm_mode else "Offline Deterministic Agent Simulator"
    yield {
        "step": "Initialization",
        "agent": "System Orchestrator",
        "status": "success",
        "message": f"Multi-Agent pipeline started successfully in {mode_label} mode.",
        "data": {"llm_mode": actual_llm_mode}
    }
    
    # ==========================================
    # STEP 1: REQUEST AGENT
    # ==========================================
    yield {
        "step": "Request Analysis & Validation",
        "agent": "Request Agent",
        "status": "running",
        "message": "Validating request against prompt injection and extracting parameters...",
        "data": {"raw_input": user_prompt}
    }
    
    parsed_request = parse_request(
        text=user_prompt, 
        use_llm=actual_llm_mode, 
        agent_runner=runner, 
        agent_instance=request_agent_inst
    )
    
    if "error" in parsed_request:
        yield {
            "step": "Request Analysis & Validation",
            "agent": "Request Agent",
            "status": "failed",
            "message": f"Request validation failed: {parsed_request['error']}",
            "data": parsed_request
        }
        return # Terminate pipeline
        
    yield {
        "step": "Request Analysis & Validation",
        "agent": "Request Agent",
        "status": "success",
        "message": f"Request parsed successfully. Category: {parsed_request.get('category')}, Location: {parsed_request.get('area')}, {parsed_request.get('district')}",
        "data": parsed_request
    }
    
    # ==========================================
    # STEP 2: VOLUNTEER AGENT
    # ==========================================
    yield {
        "step": "Volunteer Retrieval",
        "agent": "Volunteer Agent",
        "status": "running",
        "message": f"Scanning offline database for available volunteers supporting '{parsed_request.get('category')}' in '{parsed_request.get('district')}'...",
        "data": parsed_request
    }
    
    volunteers = query_volunteers(
        request_data=parsed_request,
        use_llm=actual_llm_mode,
        agent_runner=runner,
        agent_instance=volunteer_agent_inst
    )
    
    yield {
        "step": "Volunteer Retrieval",
        "agent": "Volunteer Agent",
        "status": "success",
        "message": f"Found {len(volunteers)} available matching volunteers in district '{parsed_request.get('district')}'.",
        "data": {"found_volunteers": volunteers}
    }
    
    if not volunteers:
        yield {
            "step": "Matching Engine",
            "agent": "Match Agent",
            "status": "warning",
            "message": "No volunteers match the specified criteria. Terminating match flow safely.",
            "data": {"request": parsed_request, "matches": []}
        }
        return
        
    # ==========================================
    # STEP 3: MATCH AGENT
    # ==========================================
    yield {
        "step": "Matching Engine",
        "agent": "Match Agent",
        "status": "running",
        "message": "Evaluating location proximity and compatibility scores using custom Matching Skill...",
        "data": {"request": parsed_request, "volunteers": volunteers}
    }
    
    ranked_matches = rank_matches(
        request_data=parsed_request,
        volunteers_list=volunteers,
        use_llm=actual_llm_mode,
        agent_runner=runner,
        agent_instance=match_agent_inst
    )
    
    yield {
        "step": "Matching Engine",
        "agent": "Match Agent",
        "status": "success",
        "message": f"Successfully completed match evaluation. Ranked {len(ranked_matches)} candidates.",
        "data": {"matches": ranked_matches}
    }
    
    # ==========================================
    # STEP 4: NOTIFICATION AGENT
    # ==========================================
    yield {
        "step": "Notification & Report Writing",
        "agent": "Notification Agent",
        "status": "running",
        "message": "Drafting alerts and invoking Filesystem MCP tool to record the match report...",
        "data": {"request": parsed_request, "matches": ranked_matches}
    }
    
    notification_result = process_notifications(
        request_data=parsed_request,
        matches=ranked_matches,
        use_llm=actual_llm_mode,
        agent_runner=runner,
        agent_instance=notification_agent_inst
    )
    
    yield {
        "step": "Notification & Report Writing",
        "agent": "Notification Agent",
        "status": "success",
        "message": f"Notifications generated and report saved. MCP log: {notification_result.get('mcp_log')}",
        "data": notification_result
    }
    
    yield {
        "step": "Pipeline Completion",
        "agent": "System Orchestrator",
        "status": "success",
        "message": "Multi-agent matching workflow finished successfully.",
        "data": {
            "request": parsed_request,
            "matches": ranked_matches,
            "notifications": notification_result.get("drafts", []),
            "report_file": notification_result.get("filename"),
            "report_path": os.path.join("reports", notification_result.get("filename", ""))
        }
    }
