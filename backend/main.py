from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional
import uvicorn
import logging

from backend.mcp_client import FiMcpClient
from backend.session_store import set_active_session, get_active_session, is_session_active
from backend.agents.orchestrator import run_orchestrator
from backend.tools.net_worth import consolidate_net_worth, calculate_growth_rate
from backend.tools.debt_optimizer import optimize_debts
from backend.tools.portfolio import analyze_portfolio_holdings
from backend.tools.anomaly_detector import detect_anomalies

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FinTwinBackend")

app = FastAPI(title="FinTwin Backend", version="1.0.0")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redirect root path to static index.html
@app.get("/")
async def root_redirect():
    return RedirectResponse(url="/static/index.html")

# Mount static files folder
app.mount("/static", StaticFiles(directory="static"), name="static")

# Shared in-memory insights store for the secondary MCP server
COMPUTED_INSIGHTS_CACHE: Dict[str, Any] = {
    "net_worth_trend": {},
    "debt_payoff_plan": {},
    "portfolio_scorecard": {},
    "anomalies": {}
}

class ConnectRequest(BaseModel):
    phone_number: str
    passcode: Optional[str] = None

class ChatRequest(BaseModel):
    message: str

@app.post("/api/connect")
async def connect(request: ConnectRequest):
    try:
        client = FiMcpClient(request.phone_number, request.passcode)
        
        # Prefetch data to populate our session cache
        logger.info(f"Connecting user {request.phone_number}. Fetching initial profile...")
        
        net_worth = await client.fetch_net_worth()
        transactions = await client.fetch_transactions()
        mutual_funds = await client.fetch_mutual_funds()
        stocks = await client.fetch_stocks()
        loans = await client.fetch_loans()
        credit_cards = await client.fetch_credit_cards()
        
        session_data = {
            "phone_number": request.phone_number,
            "net_worth": net_worth,
            "transactions": transactions,
            "mutual_funds": mutual_funds,
            "stocks": stocks,
            "loans": loans,
            "credit_cards": credit_cards,
            "extra_payment": 15000.0 # Default extra monthly debt payment
        }
        
        set_active_session(session_data)
        logger.info("Connection established and session cache loaded.")
        
        # Populate insights cache
        update_insights_cache(session_data)
        
        return {
            "status": "connected",
            "phone_number": request.phone_number,
            "is_demo": client.is_demo
        }
    except Exception as e:
        logger.error(f"Connect error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/status")
async def status():
    session = get_active_session()
    if is_session_active():
        return {
            "connected": True,
            "phone_number": session.get("phone_number"),
            "is_demo": (session.get("phone_number") == "9999999999")
        }
    return {"connected": False}

@app.post("/api/chat")
async def chat(request: ChatRequest):
    if not is_session_active():
        raise HTTPException(status_code=400, detail="No active session. Connect account first.")
        
    try:
        response_text, agent_name, raw_data_used = await run_orchestrator(request.message)
        return {
            "response": response_text,
            "agent": agent_name,
            "data_used": raw_data_used
        }
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard")
async def dashboard(extra_payment: float = Query(15000.0, alias="extra_payment")):
    if not is_session_active():
        raise HTTPException(status_code=400, detail="No active session. Connect account first.")
        
    session = get_active_session()
    session["extra_payment"] = extra_payment
    
    try:
        # Run calculations using deterministic tools
        assets = session.get("net_worth", {}).get("assets", {})
        liabilities = session.get("net_worth", {}).get("liabilities", {})
        nw_history = session.get("net_worth", {}).get("net_worth_history", [])
        
        nw_summary = consolidate_net_worth(assets, liabilities)
        nw_growth = calculate_growth_rate(nw_history)
        nw_summary.update(nw_growth)
        
        loans = session.get("loans", [])
        credit_cards = session.get("credit_cards", [])
        debts = []
        for l in loans:
            debts.append({"name": l["name"], "principal": l["principal"], "rate": l["rate"], "min_payment": l["min_payment"]})
        for cc in credit_cards:
            debts.append({"name": cc["name"], "principal": cc["principal"], "rate": cc["rate"], "min_payment": cc["min_payment"]})
            
        debt_plan = optimize_debts(debts, extra_payment)
        
        mfs = session.get("mutual_funds", [])
        stocks = session.get("stocks", [])
        portfolio_scorecard = analyze_portfolio_holdings(mfs, stocks, benchmark_rate=0.12)
        
        txs = session.get("transactions", [])
        anomalies = detect_anomalies(txs)
        
        # Save computed details for Dashboard and MCP server
        dashboard_data = {
            "net_worth": nw_summary,
            "debt_plan": debt_plan,
            "portfolio": portfolio_scorecard,
            "anomalies": anomalies
        }
        
        # Update cache
        COMPUTED_INSIGHTS_CACHE["net_worth_trend"] = nw_summary
        COMPUTED_INSIGHTS_CACHE["debt_payoff_plan"] = debt_plan
        COMPUTED_INSIGHTS_CACHE["portfolio_scorecard"] = portfolio_scorecard
        COMPUTED_INSIGHTS_CACHE["anomalies"] = anomalies
        
        return dashboard_data
        
    except Exception as e:
        logger.error(f"Dashboard calculation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/insights/computed")
async def get_computed_insights():
    """
    Exposes computed insights for the secondary MCP server to read.
    """
    return COMPUTED_INSIGHTS_CACHE

def update_insights_cache(session_data: Dict[str, Any]):
    """
    Prefills the insights cache with basic outputs.
    """
    try:
        assets = session_data.get("net_worth", {}).get("assets", {})
        liabilities = session_data.get("net_worth", {}).get("liabilities", {})
        nw_history = session_data.get("net_worth", {}).get("net_worth_history", [])
        nw_summary = consolidate_net_worth(assets, liabilities)
        nw_growth = calculate_growth_rate(nw_history)
        nw_summary.update(nw_growth)
        
        COMPUTED_INSIGHTS_CACHE["net_worth_trend"] = nw_summary
        logger.info("Computed insights cache prefilled.")
    except Exception as e:
        logger.error(f"Cache prefill failed: {str(e)}")

@app.post("/api/logout")
async def logout():
    set_active_session({})
    COMPUTED_INSIGHTS_CACHE["net_worth_trend"] = {}
    COMPUTED_INSIGHTS_CACHE["debt_payoff_plan"] = {}
    COMPUTED_INSIGHTS_CACHE["portfolio_scorecard"] = {}
    COMPUTED_INSIGHTS_CACHE["anomalies"] = {}
    return {"status": "logged_out"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
