import streamlit as st
import httpx
import json

st.set_page_config(
    page_title="FinTwin — AI Financial Twin",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Sleek CSS for Premium Aesthetics
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    .stApp {
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
        color: #f1f5f9;
    }
    
    .glass-card {
        background: rgba(30, 27, 75, 0.4);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
    }
    
    .alert-card {
        background: rgba(239, 68, 68, 0.1);
        border-left: 5px solid #ef4444;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    
    .success-card {
        background: rgba(16, 185, 129, 0.1);
        border-left: 5px solid #10b981;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    
    .info-card {
        background: rgba(59, 130, 246, 0.1);
        border-left: 5px solid #3b82f6;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 12px;
    }
    
    h1, h2, h3 {
        color: #f8fafc !important;
        font-weight: 800 !important;
    }
    
    .agent-tag {
        font-size: 0.8rem;
        background: linear-gradient(90deg, #6366f1 0%, #4f46e5 100%);
        padding: 4px 8px;
        border-radius: 9999px;
        font-weight: 600;
        margin-bottom: 8px;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

BACKEND_URL = "http://127.0.0.1:8000"

# Initialize Session State
if "connected" not in st.session_state:
    st.session_state.connected = False
if "phone_number" not in st.session_state:
    st.session_state.phone_number = ""
if "is_demo" not in st.session_state:
    st.session_state.is_demo = False
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "dashboard_data" not in st.session_state:
    st.session_state.dashboard_data = None

# Check connection status from backend on load
if not st.session_state.connected:
    try:
        response = httpx.get(f"{BACKEND_URL}/api/status")
        if response.status_code == 200:
            status_data = response.json()
            if status_data.get("connected"):
                st.session_state.connected = True
                st.session_state.phone_number = status_data.get("phone_number")
                st.session_state.is_demo = status_data.get("is_demo")
    except Exception:
        pass

# Sidebar details & Logout
with st.sidebar:
    st.markdown("## 🤖 FinTwin Status")
    if st.session_state.connected:
        st.markdown(f"**Connected User**: `{st.session_state.phone_number}`")
        if st.session_state.is_demo:
            st.info("💡 Running in Demo Mode (Mock data)")
        else:
            st.success("✅ Connected to Fi Money Live")
            
        if st.button("Disconnect Session"):
            try:
                httpx.post(f"{BACKEND_URL}/api/logout")
            except Exception:
                pass
            st.session_state.connected = False
            st.session_state.phone_number = ""
            st.session_state.chat_history = []
            st.session_state.dashboard_data = None
            st.rerun()
    else:
        st.warning("⚠️ Wallet not connected")
        
    st.markdown("---")
    st.markdown("### How to Connect (Real Account)")
    st.markdown("1. Open the **Fi Money App** on your phone.\n2. Tap the **Net Worth** section.\n3. Locate **Talk to AI** and generate a temporary **Passcode**.\n4. Input your registered phone number and generated passcode on the right.")

# 1. CONNECT FLOW PAGE
if not st.session_state.connected:
    st.markdown("<div style='text-align: center; margin-top: 50px;'>", unsafe_allow_html=True)
    st.title("🛡️ FinTwin — AI Financial Digital Twin")
    st.markdown("##### Connect your Fi Money account securely via Model Context Protocol (MCP) to spawn your specialist agents.")
    st.markdown("</div>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.subheader("Login with Fi Credentials")
        phone = st.text_input("Registered Phone Number", placeholder="e.g. 9999999999 (use this for demo mode)")
        passcode = st.text_input("Fi Generated Passcode (Optional for demo)", type="password", placeholder="e.g. 123456")
        
        if st.button("Establish Secure Connection", use_container_width=True):
            if not phone:
                st.error("Phone number is required.")
            else:
                with st.spinner("Connecting to Fi MCP Server..."):
                    try:
                        payload = {"phone_number": phone, "passcode": passcode if passcode else None}
                        res = httpx.post(f"{BACKEND_URL}/api/connect", json=payload, timeout=20.0)
                        if res.status_code == 200:
                            data = res.json()
                            st.session_state.connected = True
                            st.session_state.phone_number = data["phone_number"]
                            st.session_state.is_demo = data["is_demo"]
                            st.success("Session successfully connected!")
                            # Pre-load dashboard data
                            dash_res = httpx.get(f"{BACKEND_URL}/api/dashboard")
                            if dash_res.status_code == 200:
                                st.session_state.dashboard_data = dash_res.json()
                            st.rerun()
                        else:
                            error_msg = res.json().get("detail", "Unknown connection failure.")
                            st.error(f"Connection Failed: {error_msg}")
                    except Exception as e:
                        st.error(f"Error connecting to backend: {str(e)}")
        st.markdown("</div>", unsafe_allow_html=True)

# 2. CHAT INTERFACE & CHATBOT
else:
    # Trigger dashboard data load if missing
    if st.session_state.dashboard_data is None:
        try:
            dash_res = httpx.get(f"{BACKEND_URL}/api/dashboard")
            if dash_res.status_code == 200:
                st.session_state.dashboard_data = dash_res.json()
        except Exception:
            pass

    st.title("🤖 Chat with your FinTwin Specialist Agents")
    st.markdown("Ask natural language queries like *'How is my net worth growing?'*, *'Can I afford a ₹50L home loan?'*, or *'I have 2 lakhs, what can I do with it?'*")
    
    # Render Proactive Push Notifications & Cash Surplus Advisory
    st.markdown("### 🔔 Active Digital Twin Insights")
    insights_col, alerts_col = st.columns(2)
    
    with insights_col:
        # Check bank balance for surplus alert
        if st.session_state.dashboard_data:
            nw = st.session_state.dashboard_data.get("net_worth", {})
            bank_bal = nw.get("asset_breakdown", {}).get("bank_balances", 0.0)
            if bank_bal >= 150000.0:
                st.markdown(f"""
                <div class="success-card">
                    <strong>💡 Proactive Surplus Cash Alert</strong><br/>
                    You currently have <strong>₹{bank_bal:,.2f}</strong> sitting idle in your bank accounts. 
                    This exceeds your recommended emergency reserve. Ask the Twin: <em>"I have 2 lakhs, what should I do with it?"</em> to see optimization strategies.
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="info-card">
                    <strong>💡 Cash Management Tip</strong><br/>
                    Keep your savings parking in high-yield sweep accounts to outpace inflation.
                </div>
                """, unsafe_allow_html=True)

    with alerts_col:
        # Check for outstanding high cost credit card debt
        if st.session_state.dashboard_data:
            debt_plan = st.session_state.dashboard_data.get("debt_plan", {})
            cc_balance = nw.get("liability_breakdown", {}).get("credit_cards", 0.0)
            if cc_balance > 0.0:
                st.markdown(f"""
                <div class="alert-card">
                    <strong>🚨 Toxic Debt Alert</strong><br/>
                    You are carrying <strong>₹{cc_balance:,.2f}</strong> in outstanding credit card debt with APRs up to 42%. 
                    Paying this off saves you up to <strong>₹{debt_plan.get('comparison', {}).get('interest_savings', 0):,.2f}</strong> in interest charges.
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="success-card">
                    <strong>✅ Debt Shield Active</strong><br/>
                    Excellent! You are carrying 0 high-interest credit card debt.
                </div>
                """, unsafe_allow_html=True)

    st.markdown("---")
    
    # Render Chat History
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant":
                st.markdown(f"<span class='agent-tag'>{msg['agent']}</span>", unsafe_allow_html=True)
            st.markdown(msg["content"])
            
            # Show disclosure of raw data used
            if msg.get("data_used"):
                with st.expander("🔍 What data was used to answer this?"):
                    st.json(msg["data_used"])

    # User Input
    if user_query := st.chat_input("Ask your Twin a question..."):
        # Append User Message
        st.session_state.chat_history.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)
            
        # Call Backend
        with st.chat_message("assistant"):
            with st.spinner("Twin agents analyzing data..."):
                try:
                    payload = {"message": user_query}
                    res = httpx.post(f"{BACKEND_URL}/api/chat", json=payload, timeout=30.0)
                    if res.status_code == 200:
                        data = res.json()
                        response_text = data["response"]
                        agent_name = data["agent"]
                        raw_data = data["data_used"]
                        
                        st.markdown(f"<span class='agent-tag'>{agent_name}</span>", unsafe_allow_html=True)
                        st.markdown(response_text)
                        
                        # Add to session chat history
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "agent": agent_name,
                            "content": response_text,
                            "data_used": raw_data
                        })
                        
                        with st.expander("🔍 What data was used to answer this?"):
                            st.json(raw_data)
                    else:
                        st.error("Failed to fetch response from twin orchestrator.")
                except Exception as e:
                    st.error(f"Error communicating with Twin backend: {str(e)}")
        st.rerun()
