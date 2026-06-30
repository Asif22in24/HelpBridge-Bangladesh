# 🤝 HelpBridge Bangladesh: AI-Powered Multi-Agent Response Network
**Track:** Agents for Good | **Google AI Agents: Intensive Vibe Coding Capstone Project**

HelpBridge Bangladesh is a complete, beginner-friendly, offline-first multi-agent system designed to address a critical humanitarian challenge: **matching emergency requests (food, blood, medicine, shelter, volunteers) with nearby, compatible volunteers in Bangladesh.** 

The system is built on top of the **Google Agent Development Kit (ADK)** and features a modern, high-fidelity Streamlit dashboard. To ensure a seamless developer experience, it operates in dual-mode: using Google Gemini models when an API key is provided, or a high-performance local simulation runner when offline.

---

## 📸 Architecture & Workflow Overview
The system splits the matching problem into a sequential chain of 4 specialized AI Agents:

```mermaid
graph TD
    A[User Natural Language Request] --> B[Request Agent]
    B -->|1. Security Scan & Injection Shield| C{Valid?}
    C -->|No| D[Abort Pipeline & Alert User]
    C -->|Yes: JSON request parameters| E[Volunteer Agent]
    E -->|2. Query data/volunteers.json via Tool| F[Match Agent]
    F -->|3. Score & Rank via Custom Matching Skill| G[Notification Agent]
    G -->|4. Draft SMS Alerts & Invoke Filesystem MCP| H[Match Report Saved / reports/ folder]
    H --> I[Live Dashboard Visualizer]
```

### 1. Request Agent (`agents/request_agent.py`)
- **Role:** Parse and validate natural language inputs.
- **Security features:** Runs a **Prompt Injection Shield** filtering override requests (e.g. *"ignore all previous instructions..."*).
- **Output:** Structured request JSON (requester name, contact, category, location district/area, blood group, details).

### 2. Volunteer Agent (`agents/volunteer_agent.py`)
- **Role:** Retrieve eligible helper records from the offline database (`data/volunteers.json`).
- **Tool integration:** Exposes `get_available_volunteers` as a tool to filter active volunteers in the matching category and district.

### 3. Match Agent (`agents/match_agent.py`)
- **Role:** Rank candidates.
- **Tool integration:** Invokes the **Matching Skill** to calculate compatibility and proximity.

### 4. Notification Agent (`agents/notification_agent.py`)
- **Role:** Generate notifications and reports.
- **MCP tool integration:** Calls the **Filesystem MCP tool** (`filesystem_mcp_save_report`) to write a beautiful Markdown report to the `./reports/` directory.
- **Output:** Localization-tailored draft SMS/WhatsApp alerts for the matched volunteers.

---

## 🛠️ Custom Matching Skill (`skills/matching_skill.py`)
The system evaluates matches using a detailed proximity scoring algorithm:
1. **Category Match (40 pts):** Must match the request category.
2. **Location Match (Max 40 pts):** 
   - **40 pts** if in the exact same Area and District (e.g., Dhanmondi, Dhaka).
   - **20 pts** if in the same District but different Area (e.g., Mirpur, Dhaka vs. Dhanmondi, Dhaka).
   - **0 pts** if in a different District (e.g., Chittagong vs. Dhaka).
3. **Blood Compatibility (Max 20 pts):** Evaluates actual clinical blood groups (O- can donate to anyone, AB+ can receive from anyone, etc.) to ensure only compatible donors match.

---

## 📂 Folder Structure
```
Capstone project/
├── data/
│   ├── requests.json         # Past help requests database
│   └── volunteers.json       # Registered volunteers database
├── skills/
│   ├── __init__.py
│   └── matching_skill.py     # Location proximity & blood matching skill
├── agents/
│   ├── __init__.py
│   ├── request_agent.py      # Request parser & prompt injection shield
│   ├── volunteer_agent.py    # Database query tool provider
│   ├── match_agent.py        # Candidate ranker & matching skill tool user
│   ├── notification_agent.py # SMS generator & Filesystem MCP writer
│   └── orchestrator.py       # Sequential runner & live logs compiler
├── reports/                  # Match reports folder (managed by Filesystem MCP)
├── app.py                    # Streamlit premium interface
├── requirements.txt          # PIP package requirements
└── README.md                 # Documentation & setup guide
```

---

## 🚀 Setup & Execution Instructions

### Prerequisites
Make sure you have **Python 3.10+** installed on your system.

### 1. Clone & Navigate
Place the project files inside your workspace folder, then open a terminal in that folder.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Streamlit Dashboard
```bash
streamlit run app.py
```
The application will automatically open in your default browser at `http://localhost:8501`.

---

## 💡 How to Test and Interact with the App

1. **Test Offline Mode (No Setup Required):**
   - Submit one of the preloaded sample prompts in the text box (e.g. *O- blood request in Dhanmondi*).
   - Click **Run Multi-Agent Matching Network**.
   - Watch the live log visualizer show step-by-step agent outputs and view the resulting matched volunteers, notification drafts, and download the generated report file.
   
2. **Test Google ADK Mode (Gemini LLM):**
   - Retrieve a Gemini API Key from [Google AI Studio](https://aistudio.google.com/).
   - Paste it into the **Google API Key** field in the sidebar control center.
   - Run a query again. The system will initialize the `google-adk` framework and delegate tasks to Gemini-powered agents calling python functions as tools.

3. **Register New Volunteers:**
   - Use the registration form in the sidebar to add a new volunteer. 
   - Enter a location like `Dhanmondi` and check how it changes the score ranking for local requests.
   
4. **Toggle Volunteer Availability:**
   - Change a volunteer's status to `Busy` in the **Volunteer Network Directory** tab to observe how the agents filter them out in subsequent match requests.

---

## 🏆 Capstone Evaluation Criteria Alignment
- **Agent Collaboration:** Employs a strict 4-agent delegation architecture where agents use other tools to gather data, score compatibility, write files, and notify users.
- **Real-World Impact:** Addresses disaster relief and emergency medical matching in Bangladesh (Agents for Good track).
- **Security & Safety:** Features a built-in input verification shield protecting the agents from prompt injection attacks.
- **Aesthetic Excellence:** Injects customized typography (Plus Jakarta Sans, Outfit) and custom CSS gradients/glassmorphism borders to build a stunning, premium interface.
- **Local & Robust:** Uses offline files, requires zero database configurations, and features a bulletproof fallback simulator making it run perfectly for judges.
