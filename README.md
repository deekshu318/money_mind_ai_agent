# FinTwin — AI Financial Digital Twin

FinTwin is a full-stack personal finance application that connects to the Fi Money MCP server (or runs in demo mode with mock data), orchestrates user queries via Gemini to 5 specialist AI agents, and visualizes financial insights on a modern, glassmorphic Streamlit dashboard.

---

## Architecture Diagram

```mermaid
flowchart TD
    User([User Chat/Voice]) --> Streamlit[Streamlit Frontend]
    Streamlit -->|HTTP Chat Query| FastAPI[FastAPI Backend]
    Streamlit -->|HTTP Dashboard Request| FastAPI
    
    FastAPI -->|Orchestrates| Gemini[Gemini Orchestrator]
    Gemini -->|Selects & Calls| Tools[Deterministic Math Tools]
    
    Tools --> NW[Net Worth Calc]
    Tools --> MC[Monte Carlo Projection]
    Tools --> Debt[Avalanche vs Snowball]
    Tools --> Port[XIRR / CAGR Solver]
    Tools --> Anom[Forensic Z-Score & Clustering]
    
    FastAPI -->|Data Connection| Client[Fi MCP Client]
    Client -->|Real Account| RealServer[Fi MCP Stream - 8080]
    Client -->|Demo Mode| LocalMock[Mock JSON Files - 9999999999]
    
    FastAPI -->|Caches| ComputedCache[Computed Insights Cache]
    ComputedCache -->|Exposes| FT_MCP[FinTwin Insights MCP Server - 8001]
    FT_MCP -.->|User owns insights| ExtClient([External MCP Clients])
```

---

## Tech Stack
*   **Reasoning/Orchestration**: Gemini (via the `google-genai` SDK and Gemini's Function-Calling API).
*   **Backend**: FastAPI (Python) for caching sessions and aggregating dashboard parameters.
*   **Frontend**: Streamlit (Pure Python) with Plotly visualization.
*   **Secondary MCP Server**: Exposes computed net worth trends, debt plans, portfolio scores, and spending anomalies via Python's `mcp` SDK (`FastMCP`).

---

## The 5 Specialist Agents (+ 1 Surplus Advisor)
Gemini **never** performs calculations. Instead, it routes queries to the corresponding deterministic Python math tools, gets the JSON output, and passes it to the specialist persona for explanation:

1.  **Net Worth Analyst**: Summarizes assets and liabilities, calculates growth rate MoM, and explains balance sheet health.
2.  **Goal Simulator**: Performs a **1,000-run Monte Carlo simulation** to output confidence ranges (P10/P50/P90) and goal success probability.
3.  **Debt Optimizer**: Runs a month-by-month payment simulation comparing **Debt Avalanche** and **Debt Snowball** payoff plans.
4.  **Portfolio Health Checker**: Solves for lump-sum **CAGR** and transaction-level **XIRR** (using a pure-Python Secant solver) to flag holdings that underperform a Nifty 50 benchmark.
5.  **Anomaly Detector**: Uses a **leave-one-out rolling Z-Score** to flag spending spikes and groups merchant transactions to isolate active/forgotten recurring subscriptions.
6.  **Surplus Cash Advisor (Bonus)**: Evaluates the entire balance sheet to suggest prioritized deployment of excess cash (e.g. paying toxic debt vs emergency funding vs investing).

---

## Installation & Setup

### 1. Set environment variables
FinTwin uses Gemini for orchestration. Set your Gemini API key in your terminal:
```powershell
# Windows PowerShell
$env:GEMINI_API_KEY="your_api_key_here"
```

### 2. Start all services using `run.py`
We provide a single cross-platform python orchestrator script that automatically installs dependencies, boots the FastAPI backend, launches the Streamlit frontend, and starts the secondary MCP server:
```bash
python run.py
```
*   **FastAPI Backend**: `http://127.0.0.1:8000`
*   **Secondary MCP Server**: `http://127.0.0.1:8001`
*   **Streamlit Frontend**: Automatically opens in browser.

---

## 60-90s Scripted Demo Flow

To demonstrate the power of the digital twin twin agents, follow this step-by-step chat guide:

1.  **Log in to Demo Mode**:
    *   On the login page, enter phone number: `9999999999` and click **Establish Secure Connection** (passcode is optional).
2.  **Step 1: Check Net Worth**:
    *   *Input*: "How's my net worth growing?"
    *   *Agent active*: **Net Worth Analyst**
    *   *Expected behavior*: The agent presents the assets (cash, mutual funds, stocks, EPF) vs liabilities (credit cards, loans), showing a net worth of ₹8,00,000 and last month's growth rate. Expand **"What data was used to answer this?"** to view the raw JSON.
3.  **Step 2: Check Portfolio Health**:
    *   *Input*: "Which SIPs underperformed the market?"
    *   *Agent active*: **Portfolio Health Checker**
    *   *Expected behavior*: Evaluates the CAGR/XIRR of holdings against the 12% benchmark index. Flags underperformers.
4.  **Step 3: Goal Projection**:
    *   *Input*: "Can I afford a ₹50L home loan at 40?"
    *   *Agent active*: **Goal Simulator**
    *   *Expected behavior*: Runs a Monte Carlo simulation. Outputs success probability, P10 pessimistic, P50 expected, and P90 optimistic timelines.
5.  **Step 4: Surplus Cash Deployment**:
    *   *Input*: "I have 2 lakhs money, based on my profile what can I do with it?"
    *   *Agent active*: **Surplus Cash Advisor**
    *   *Expected behavior*: Evaluates active liabilities and savings. Advises repaying the toxic credit card debt of ₹1,00,000 (which accrues 36-42% interest), filling the emergency fund, and investing the rest.
6.  **Interactive Dashboard**:
    *   Navigate to the **Dashboard** page from the sidebar to inspect interactive Plotly charts representing these insights. Use the sidebar slider to see the remaining debt principal change in real-time as you increase extra monthly prepayments!
