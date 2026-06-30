"""
Utility functions for HelpBridge Bangladesh agents.
"""

from google.adk import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

def run_agent_with_adk(agent_instance, prompt_text: str) -> str:
    """
    Helper to execute an ADK Agent using Runner in ADK v2.3.0.
    """
    session_service = InMemorySessionService()
    runner = Runner(
        agent=agent_instance, 
        app_name="HelpBridge", 
        session_service=session_service, 
        auto_create_session=True
    )
    
    msg = types.Content(parts=[types.Part(text=prompt_text)])
    response_text = ""
    
    # runner.run is a synchronous generator yielding Event objects
    for event in runner.run(user_id="user_run", session_id="session_run", new_message=msg):
        if event.error_message:
            raise Exception(event.error_message)
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_text += part.text
                    
    return response_text
