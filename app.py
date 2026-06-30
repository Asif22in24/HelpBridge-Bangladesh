import streamlit as st
import pandas as pd
import json
import os
import html
from datetime import datetime

# Import agent modules
from agents.orchestrator import run_multi_agent_pipeline, get_sdk_status
from agents.volunteer_agent import load_volunteers, add_volunteer, save_volunteers

# Set page config
st.set_page_config(
    page_title="HelpBridge Bangladesh | AI Agents for Good",
    page_icon="🤝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS
st.markdown("""
<style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&family=Plus+Jakarta+Sans:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
    }

    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0e1117 0%, #151b26 100%);
        color: #e2e8f0;
    }
    
    /* Header card design */
    .header-card {
        background: rgba(30, 41, 59, 0.45);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 30px;
        margin-bottom: 25px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.2);
    }
    
    .header-title {
        background: linear-gradient(90deg, #10b981 0%, #3b82f6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.8rem;
        font-weight: 800;
        margin: 0;
        padding-bottom: 5px;
    }
    
    /* Agent status styling */
    .agent-log-card {
        background: rgba(30, 41, 59, 0.6);
        border-left: 5px solid #3b82f6;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    
    .agent-log-success { border-left-color: #10b981; }
    .agent-log-running { border-left-color: #3b82f6; }
    .agent-log-warning { border-left-color: #f59e0b; }
    .agent-log-failed { border-left-color: #ef4444; }

    /* Custom KPI Metric boxes */
    .kpi-box {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: #10b981;
        margin: 0;
    }
    
    .kpi-label {
        font-size: 0.9rem;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 5px;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to load past requests
REQUESTS_FILE = os.path.join(os.path.dirname(__file__), "data", "requests.json")
def load_requests():
    if not os.path.exists(REQUESTS_FILE):
        return []
    try:
        with open(REQUESTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return []

def add_request(req):
    requests = load_requests()
    # Use max existing ID number to avoid collisions after deletions
    max_num = 0
    for r in requests:
        try:
            num = int(r.get("id", "REQ-000").split("-")[1])
            if num > max_num:
                max_num = num
        except (ValueError, IndexError):
            pass
    req["id"] = f"REQ-{max_num + 1:03d}"
    req["timestamp"] = datetime.now().isoformat()
    requests.append(req)
    try:
        with open(REQUESTS_FILE, 'w', encoding='utf-8') as f:
            json.dump(requests, f, indent=2)
        return True
    except Exception:
        return False

# App title and header card
st.markdown("""
<div class="header-card">
    <div style="display: flex; align-items: center; gap: 15px;">
        <span style="font-size: 3.5rem;">🤝</span>
        <div>
            <h1 class="header-title">HelpBridge Bangladesh</h1>
            <p style="margin: 5px 0 0 0; color: #94a3b8; font-size: 1.15rem; font-weight: 400;">
                AI-Powered Multi-Agent Response Network & Volunteer Matchmaker
            </p>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Sidebar layout
with st.sidebar:
    st.markdown("### ⚙️ System Control Center")
    sdk_status = get_sdk_status()
    
    # Mode selection
    if sdk_status["has_adk_installed"]:
        st.success("✅ Google ADK Library Installed")
    else:
        st.warning("⚠️ Google ADK Not Found. Running in offline/simulation mode.")
        
    api_key_input = st.text_input(
        "Google API Key (Optional)",
        type="password",
        placeholder="AIzaSy...",
        help="Provide a Google AI Studio API key to enable actual Gemini LLM Agent matching. If empty, the app runs in fallback emulator mode."
    )
    
    if api_key_input:
        st.info("🔌 API Key Loaded - Gemini Mode Active")
        use_llm = True
    else:
        st.caption("ℹ️ Running in Offline Deterministic Agent Simulator Mode. No API Key required.")
        use_llm = False
        
    st.markdown("---")
    st.markdown("### 📊 Network Statistics")
    vols = load_volunteers()
    reqs = load_requests()
    
    total_vols = len(vols)
    available_vols = sum(1 for v in vols if v.get("availability") == "Available")
    pending_reqs = sum(1 for r in reqs if r.get("status") == "Pending")
    
    col_sb1, col_sb2 = st.columns(2)
    with col_sb1:
        st.markdown(f"""
        <div class="kpi-box">
            <p class="kpi-value">{total_vols}</p>
            <p class="kpi-label">Volunteers</p>
        </div>
        """, unsafe_allow_html=True)
    with col_sb2:
        st.markdown(f"""
        <div class="kpi-box" style="border-color: rgba(16, 185, 129, 0.3);">
            <p class="kpi-value" style="color: #3b82f6;">{available_vols}</p>
            <p class="kpi-label">Available</p>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown(f"""
    <div class="kpi-box" style="margin-top: 15px; border-color: rgba(245, 158, 11, 0.3);">
        <p class="kpi-value" style="color: #f59e0b;">{pending_reqs}</p>
        <p class="kpi-label">Pending Help Requests</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🙋‍♂️ Register as a Volunteer")
    with st.form("volunteer_form", clear_on_submit=True):
        v_name = st.text_input("Full Name", placeholder="e.g. Mahmudul Hasan")
        v_phone = st.text_input("Phone Number", placeholder="e.g. +88017XXXXXXXX")
        
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            v_district = st.selectbox("District", ["Dhaka", "Chittagong", "Sylhet", "Rajshahi", "Khulna", "Barisal", "Rangpur", "Mymensingh"])
        with col_f2:
            v_area = st.text_input("Area", placeholder="e.g. Dhanmondi")
            
        v_categories = st.multiselect("Can Assist With", ["Food", "Blood", "Medicine", "Shelter", "Volunteer"])
        
        col_f3, col_f4 = st.columns(2)
        with col_f3:
            v_blood = st.selectbox("Blood Group", ["N/A", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"])
        with col_f4:
            v_avail = st.selectbox("Availability", ["Available", "Busy"])
            
        v_skills = st.text_area("Skills / Equipment Details", placeholder="e.g. Has a motorbike, certified in First Aid.")
        
        submitted = st.form_submit_button("Submit Application")
        if submitted:
            if v_name and v_phone and v_district and v_area and v_categories:
                new_v = {
                    "name": v_name,
                    "phone": v_phone,
                    "district": v_district,
                    "area": v_area,
                    "categories": v_categories,
                    "blood_group": None if v_blood == "N/A" else v_blood,
                    "availability": v_avail,
                    "skills": v_skills
                }
                if add_volunteer(new_v):
                    st.success("🎉 Volunteer registration successful! Thank you.")
                    st.rerun()
                else:
                    st.error("Failed to register. Please check system files.")
            else:
                st.error("Please fill in all required fields (Name, Phone, District, Area, and Categories).")

# Main tabs
tab1, tab2, tab3 = st.tabs(["🚨 Request Help & Match", "👥 Volunteer Network Directory", "📋 Past Reports & Requests"])

# TAB 1: Help request and multi-agent matching
with tab1:
    col_l, col_r = st.columns([1, 1])
    
    with col_l:
        st.markdown("### Describe the Emergency Request")
        st.caption("Tell the system what you need, where you are, and how to contact you. Natural language queries are parsed automatically by the Request Agent.")
        
        example_prompts = [
            "Select an example request...",
            "Need 1 bag of O- blood urgently in Dhanmondi, Dhaka for an elderly patient. Call Rahat at 01722334455.",
            "Flood warning: Urgent emergency food packages and temporary shelter needed for 20 families in Halishahar, Chittagong. Contact Tanvir at 01833445566.",
            "I need a volunteer with first-aid skills and a motorbike in Mirpur, Dhaka to deliver critical medicine to an isolated family. Contact 01944556677."
        ]
        selected_example = st.selectbox("💡 Load Sample Request (Optional)", example_prompts)
        
        user_input_placeholder = "Explain who needs help, what type of help (food, blood, medicine, shelter, volunteer), location (area and district), and phone number..."
        
        # Determine if we should populate with example
        default_text = ""
        if selected_example != "Select an example request...":
            default_text = selected_example
            
        user_request_text = st.text_area("✍️ Emergency Request Description", value=default_text, height=180, placeholder=user_input_placeholder)
        
        # Matching trigger button
        trigger_matching = st.button("🚀 Run Multi-Agent Matching Network", use_container_width=True)
        
        if trigger_matching:
            if user_request_text.strip():
                st.markdown("---")
                st.markdown("### 🔄 Multi-Agent Reasoning Logs")
                st.caption("Watch the specialized agents collaborate in real-time to analyze your request, filter candidates, run matching algorithms, draft messages, and write reports.")
                
                # Execute pipeline generator
                log_placeholder = st.empty()
                
                log_container = []
                final_pipeline_data = None
                
                # Run the pipeline generator
                for step_update in run_multi_agent_pipeline(user_request_text, use_llm=use_llm, api_key=api_key_input):
                    step_name = step_update.get("step")
                    agent_name = step_update.get("agent")
                    status_type = step_update.get("status")
                    message = step_update.get("message")
                    data = step_update.get("data")
                    
                    # Convert status to display class
                    status_class = f"agent-log-{status_type}"
                    status_emoji = {"success": "✅", "running": "⏳", "warning": "⚠️", "failed": "❌"}.get(status_type, "⚙️")
                    
                    # Store update
                    log_entry = {
                        "name": step_name,
                        "agent": agent_name,
                        "class": status_class,
                        "emoji": status_emoji,
                        "msg": message,
                        "data": data
                    }
                    
                    # Insert at the beginning or end of log display
                    log_container.append(log_entry)
                    
                    # Render all logs in container
                    with log_placeholder.container():
                        for entry in log_container:
                            st.markdown(f"""
                            <div class="agent-log-card {entry['class']}">
                                <strong>{entry['emoji']} {entry['name']}</strong> &nbsp;|&nbsp; 
                                <span>Agent: <em>{entry['agent']}</em></span><br>
                                <span style="font-size: 0.95rem; color: #cbd5e1;">{entry['msg']}</span>
                            </div>
                            """, unsafe_allow_html=True)
                            with st.expander(f"🔍 Technical Data for {entry['agent']}", expanded=False):
                                st.json(entry['data'])
                    
                    # Capture final result data
                    if step_name == "Pipeline Completion" and status_type == "success":
                        final_pipeline_data = data
                
                # If pipeline finished successfully, record the request in the requests history
                if final_pipeline_data:
                    req_info = final_pipeline_data.get("request", {})
                    req_obj = {
                        "name": req_info.get("name", "Anonymous"),
                        "phone": req_info.get("phone", "Unknown"),
                        "district": req_info.get("district", "Dhaka"),
                        "area": req_info.get("area", "Unknown"),
                        "category": req_info.get("category", "Volunteer"),
                        "blood_group": req_info.get("blood_group"),
                        "details": req_info.get("details", user_request_text),
                        "status": "Matched" if final_pipeline_data.get("matches") else "Pending"
                    }
                    add_request(req_obj)
                    st.session_state["pipeline_results"] = final_pipeline_data
                    st.success("🎯 Matching completed! View results on the right panel.")
                    st.rerun()
            else:
                st.error("Please enter a help request description before running.")

    with col_r:
        st.markdown("### 🎯 Match Results & Notifications")
        if "pipeline_results" in st.session_state:
            res = st.session_state["pipeline_results"]
            req = res.get("request", {})
            matches = res.get("matches", [])
            drafts = res.get("notifications", [])
            
            # Display parsed details
            st.markdown(f"""
            <div style="background: rgba(30, 41, 59, 0.3); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 8px; padding: 15px; margin-bottom: 20px;">
                <h5 style="margin:0 0 10px 0; color:#3b82f6;">Parsed Request Information</h5>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; font-size: 0.9rem;">
                    <div><strong>Requester:</strong> {req.get('name')}</div>
                    <div><strong>Contact:</strong> {req.get('phone')}</div>
                    <div><strong>Category:</strong> {req.get('category')}</div>
                    <div><strong>Blood Group:</strong> {req.get('blood_group') or 'N/A'}</div>
                    <div><strong>Location:</strong> {req.get('area')}, {req.get('district')}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Match list
            if not matches:
                st.warning("⚠️ No available matching volunteers were found in this area. You can check the directory to toggle availability or register new volunteers.")
            else:
                st.markdown(f"#### Ranked Volunteer Matches ({len(matches)})")
                for m in matches:
                    vol = m["volunteer"]
                    score = m["score"]
                    color = "#10b981" if score >= 80 else "#3b82f6" if score >= 50 else "#f59e0b"
                    
                    st.markdown(f"""
                    <div style="background: rgba(30, 41, 59, 0.4); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 8px; padding: 15px; margin-bottom: 15px;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-weight: 600; font-size: 1.1rem; color: #f8fafc;">👤 {vol['name']}</span>
                            <span style="background: {color}; color: #0f172a; padding: 2px 8px; border-radius: 20px; font-size: 0.8rem; font-weight: 700;">
                                {score}% MATCH SCORE
                            </span>
                        </div>
                        <div style="font-size: 0.9rem; color: #94a3b8; margin: 8px 0 5px 0;">
                            <strong>District/Area:</strong> {vol['district']} / {vol['area']} &nbsp;|&nbsp; <strong>Phone:</strong> {vol['phone']}
                        </div>
                        <div style="font-size: 0.9rem; color: #cbd5e1; margin-top: 5px;">
                            <strong>Skills:</strong> {vol.get('skills', 'N/A')}
                        </div>
                        <div style="margin-top: 8px; font-size: 0.8rem; color: #94a3b8;">
                            <strong>Matching Reasons:</strong> {', '.join(m['reasons'])}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Show notification drafts
                if drafts:
                    st.markdown("#### 💬 Drafted Alerts for Volunteers")
                    for dr in drafts:
                        st.markdown(f"**SMS Alert to {dr['volunteer_name']} ({dr['phone']}):**")
                        st.code(dr['message'], language="text")
                        
                # File download option for local report
                st.markdown("#### 💾 Saved Match Report")
                report_file = res.get("report_file")
                report_path = os.path.join("reports", report_file) if report_file else ""
                
                if report_path and os.path.exists(report_path):
                    with open(report_path, "r", encoding="utf-8") as rf:
                        report_content = rf.read()
                    
                    st.success(f"Report saved locally to `./reports/{report_file}` via Filesystem MCP Tool.")
                    st.download_button(
                        label="📥 Download Match Report (Markdown)",
                        data=report_content,
                        file_name=report_file,
                        mime="text/markdown",
                        use_container_width=True
                    )
        else:
            st.info("No matching workflow run yet. Enter details on the left and click 'Run Matching Network' to begin.")

# TAB 2: Volunteer Directory
with tab2:
    st.markdown("### 👥 Volunteer Registry Database")
    st.caption("Manage volunteer list and toggle availability. Registering new volunteers via the sidebar will immediately update this list.")
    
    volunteers = load_volunteers()
    
    if volunteers:
        # Filtering
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            search_query = st.text_input("🔍 Search Volunteers by Name, Area, or Skills", placeholder="e.g. Dhanmondi, first aid...")
        with col_t2:
            cat_filter = st.selectbox("Category Filter", ["All Categories", "Food", "Blood", "Medicine", "Shelter", "Volunteer"])
            
        filtered_vols = []
        for v in volunteers:
            # Query match
            q = search_query.lower()
            q_match = (
                not q or 
                q in v.get("name", "").lower() or 
                q in v.get("area", "").lower() or 
                q in v.get("district", "").lower() or 
                q in v.get("skills", "").lower()
            )
            
            # Category match
            c_match = (
                cat_filter == "All Categories" or 
                any(cat_filter.lower() in c.lower() for c in v.get("categories", []))
            )
            
            if q_match and c_match:
                filtered_vols.append(v)
                
        # Grid layout for volunteers
        if not filtered_vols:
            st.warning("No volunteers found matching those filters.")
        else:
            # Convert to DataFrame for tabular display or render beautiful cards
            df_vols = pd.DataFrame([
                {
                    "ID": v["id"],
                    "Name": v["name"],
                    "Phone": v["phone"],
                    "Location": f"{v['area']}, {v['district']}",
                    "Categories": ", ".join(v["categories"]),
                    "Blood Group": v.get("blood_group") or "N/A",
                    "Skills": v.get("skills", "N/A"),
                    "Availability": v["availability"]
                }
                for v in filtered_vols
            ])
            
            # Streamlit table
            st.dataframe(df_vols, use_container_width=True, hide_index=True)
            
            # Interactive Toggle Availability
            st.markdown("#### 🔄 Toggle Volunteer Status")
            st.caption("Change a volunteer's status to test how availability affects match scoring.")
            col_sel, col_btn = st.columns([3, 1])
            with col_sel:
                toggle_vol_id = st.selectbox("Select Volunteer by ID", [f"{v['id']} - {v['name']} ({v['availability']})" for v in volunteers])
            with col_btn:
                if st.button("Toggle Status", use_container_width=True):
                    target_id = toggle_vol_id.split(" - ")[0]
                    for v in volunteers:
                        if v["id"] == target_id:
                            v["availability"] = "Busy" if v["availability"] == "Available" else "Available"
                            break
                    save_volunteers(volunteers)
                    st.success("Volunteer status updated!")
                    st.rerun()
    else:
        st.warning("No volunteers found in the database. Please register some via the sidebar.")

# TAB 3: Past Requests & Reports Viewer
with tab3:
    st.markdown("### 📋 Submitted Emergency Requests")
    requests_history = load_requests()
    
    if requests_history:
        # Convert to DataFrame
        df_reqs = pd.DataFrame([
            {
                "ID": r.get("id", "N/A"),
                "Timestamp": r.get("timestamp", "")[:19].replace("T", " "),
                "Name": r.get("name", "Anonymous"),
                "Phone": r.get("phone", ""),
                "Location": f"{r.get('area', '')}, {r.get('district', '')}",
                "Category": r.get("category", ""),
                "Blood Group": r.get("blood_group") or "N/A",
                "Details": r.get("details", ""),
                "Status": r.get("status", "Pending")
            }
            for r in reversed(requests_history) # Show newest first
        ])
        st.dataframe(df_reqs, use_container_width=True, hide_index=True)
    else:
        st.info("No requests have been submitted yet in this session.")
        
    st.markdown("---")
    st.markdown("### 📁 Saved Match Reports Directory (Filesystem MCP)")
    
    REPORTS_DIR = os.path.join(os.path.dirname(__file__), "reports")
    if os.path.exists(REPORTS_DIR):
        report_files = [f for f in os.listdir(REPORTS_DIR) if f.endswith(".md")]
        
        if report_files:
            col_rep_sel, col_rep_view = st.columns([1, 2])
            with col_rep_sel:
                selected_report = st.selectbox("Select Report to View", sorted(report_files, reverse=True))
                
                # Delete report helper
                if st.button("🗑️ Delete Selected Report"):
                    try:
                        os.remove(os.path.join(REPORTS_DIR, selected_report))
                        st.success("Report deleted successfully.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error: {e}")
            with col_rep_view:
                st.markdown(f"#### 🔍 Report Preview: `{selected_report}`")
                report_path = os.path.join(REPORTS_DIR, selected_report)
                with open(report_path, "r", encoding="utf-8") as f:
                    content = f.read()
                # Escape HTML to prevent XSS from report content
                safe_content = html.escape(content)
                st.markdown(f"""
                <div style="background: rgba(30, 41, 59, 0.25); border: 1px solid rgba(255, 255, 255, 0.05); border-radius: 8px; padding: 20px; max-height: 400px; overflow-y: auto; white-space: pre-wrap;">
                {safe_content}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No reports saved yet. Run a matching pipeline to generate a report.")
    else:
        st.info("Reports directory does not exist yet. Run a match flow to create it.")
