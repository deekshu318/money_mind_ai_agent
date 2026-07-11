import streamlit as st
import httpx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="FinTwin — Financial Digital Twin Dashboard",
    page_icon="📊",
    layout="wide"
)

# Theme Style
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
    
    .metric-card {
        background: rgba(30, 27, 75, 0.4);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 16px;
        text-align: center;
    }
    
    .metric-value {
        font-size: 1.8rem;
        font-weight: 800;
        color: #818cf8;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #94a3b8;
    }
</style>
""", unsafe_allow_html=True)

BACKEND_URL = "http://127.0.0.1:8000"

st.title("📊 Financial Digital Twin Dashboard")
st.markdown("Consolidated real-time insights calculated by deterministic engines.")

if "connected" not in st.session_state or not st.session_state.connected:
    st.warning("⚠️ Wallet not connected. Please go to the main chat page and link your Fi Money account first.")
else:
    # Sidebar control for debt payoff
    with st.sidebar:
        st.markdown("### ⚙️ Simulator Controls")
        extra_payment = st.slider(
            "Extra Monthly Debt Payment (₹)",
            min_value=0,
            max_value=100000,
            value=15000,
            step=1000,
            help="Adjust the extra monthly cash allocated to prepaying liabilities."
        )
        
    # Fetch latest dashboard data
    with st.spinner("Recalculating Twin models..."):
        try:
            res = httpx.get(f"{BACKEND_URL}/api/dashboard?extra_payment={extra_payment}")
            if res.status_code == 200:
                data = res.json()
            else:
                st.error("Failed to load dashboard data from twin backend.")
                st.stop()
        except Exception as e:
            st.error(f"Error connecting to backend: {str(e)}")
            st.stop()
            
    # Destructure metrics
    nw = data.get("net_worth", {})
    debt_plan = data.get("debt_plan", {})
    portfolio = data.get("portfolio", {})
    anomalies = data.get("anomalies", {})
    
    # 1. TOP METRIC HERO ROW
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">₹{nw.get('net_worth', 0):,.2f}</div>
            <div class="metric-label">Net Worth</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">₹{nw.get('total_assets', 0):,.2f}</div>
            <div class="metric-label">Total Assets</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">₹{nw.get('total_liabilities', 0):,.2f}</div>
            <div class="metric-label">Total Liabilities</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{nw.get('latest_growth_rate', 0)}%</div>
            <div class="metric-label">MoM Growth Rate</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("---")
    
    # TAB VIEW FOR SECTIONS
    tab_nw, tab_debt, tab_port, tab_anom = st.tabs([
        "📈 Net Worth Trend", 
        "💸 Debt Payoff Schedules", 
        "💼 Portfolio Scorecard", 
        "🚨 Anomaly Alerts"
    ])
    
    # T1: NET WORTH TREND
    with tab_nw:
        st.subheader("Asset & Liability Trend Analysis")
        col_nw_chart, col_nw_break = st.columns([2, 1])
        
        with col_nw_chart:
            history = nw.get("history_with_growth", [])
            if history:
                df_history = pd.DataFrame(history)
                fig_nw = px.line(
                    df_history,
                    x="month",
                    y="net_worth",
                    labels={"month": "Month", "net_worth": "Net Worth (₹)"},
                    title="Net Worth Trajectory (Last 12 Months)",
                    markers=True,
                    template="plotly_dark"
                )
                fig_nw.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_family="Outfit"
                )
                st.plotly_chart(fig_nw, use_container_width=True)
            else:
                st.info("No historical net worth data available.")
                
        with col_nw_break:
            st.markdown("#### Balance Sheet Distribution")
            
            # Asset Breakdown Donut Chart
            asset_data = nw.get("asset_breakdown", {})
            df_assets = pd.DataFrame(list(asset_data.items()), columns=["Asset Class", "Value"])
            fig_assets = px.pie(
                df_assets,
                values="Value",
                names="Asset Class",
                hole=0.4,
                title="Assets",
                template="plotly_dark"
            )
            fig_assets.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Outfit"
            )
            st.plotly_chart(fig_assets, use_container_width=True)
            
    # T2: DEBT PAYOFF SCHEDULES
    with tab_debt:
        st.subheader("Avalanche vs Snowball comparative timeline")
        st.markdown(f"Currently simulating with **₹{extra_payment:,}/month** of extra payment.")
        
        col_debt_metrics, col_debt_chart = st.columns([1, 2])
        
        with col_debt_metrics:
            av_summary = debt_plan.get("avalanche", {})
            sb_summary = debt_plan.get("snowball", {})
            
            st.markdown("<br/>", unsafe_allow_html=True)
            st.markdown(f"""
            <div class="metric-card" style="margin-bottom: 12px; border-left: 4px solid #818cf8;">
                <div class="metric-value">{av_summary.get('months', 0)} months</div>
                <div class="metric-label">Debt-Free Time (Avalanche)</div>
            </div>
            <div class="metric-card" style="margin-bottom: 12px; border-left: 4px solid #c084fc;">
                <div class="metric-value">₹{av_summary.get('total_interest', 0):,.2f}</div>
                <div class="metric-label">Total Interest Paid (Avalanche)</div>
            </div>
            <div class="metric-card" style="margin-bottom: 12px; border-left: 4px solid #ef4444;">
                <div class="metric-value">₹{debt_plan.get('comparison', {}).get('interest_savings', 0):,.2f}</div>
                <div class="metric-label">Interest Saved using Best Strategy</div>
            </div>
            """, unsafe_allow_html=True)
            
        with col_debt_chart:
            # Construct DataFrame for both schedules
            av_sched = av_summary.get("schedule", [])
            sb_sched = sb_summary.get("schedule", [])
            
            if av_sched and sb_sched:
                df_av = pd.DataFrame(av_sched)
                df_sb = pd.DataFrame(sb_sched)
                
                fig_debt = go.Figure()
                fig_debt.add_trace(go.Scatter(
                    x=df_av["month"],
                    y=df_av["total_remaining"],
                    mode="lines",
                    name="Avalanche (High Interest First)",
                    line=dict(color="#818cf8", width=3)
                ))
                fig_debt.add_trace(go.Scatter(
                    x=df_sb["month"],
                    y=df_sb["total_remaining"],
                    mode="lines",
                    name="Snowball (Small Balance First)",
                    line=dict(color="#c084fc", width=3, dash="dash")
                ))
                
                fig_debt.update_layout(
                    title="Remaining Debt Principal Timeline",
                    xaxis_title="Months",
                    yaxis_title="Principal Outstanding (₹)",
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font_family="Outfit"
                )
                st.plotly_chart(fig_debt, use_container_width=True)
                
        st.markdown("#### Recommended Payment Schedule Steps:")
        st.info(debt_plan.get("recommendation", "No recommendation generated."))
        
    # T3: PORTFOLIO SCORECARD
    with tab_port:
        st.subheader("Holdings CAGR/XIRR vs Nifty 50 Benchmark")
        st.markdown(f"Comparing all assets against a Nifty 50 standard index growth rate of **{portfolio.get('benchmark_rate', 12)}%**.")
        
        # Combine Mutual Funds and Stocks for Comparison Bar Chart
        mfs = portfolio.get("mutual_funds", [])
        stocks = portfolio.get("stocks", [])
        
        holdings = []
        for f in mfs:
            holdings.append({"Holding": f["name"], "XIRR (%)": f["xirr"], "Type": "Mutual Fund", "Status": "Underperforming" if f["underperformed"] else "Outperforming"})
        for s in stocks:
            holdings.append({"Holding": s["symbol"], "XIRR (%)": s["xirr"], "Type": "Stock", "Status": "Underperforming" if s["underperformed"] else "Outperforming"})
            
        if holdings:
            df_holdings = pd.DataFrame(holdings)
            
            fig_port = px.bar(
                df_holdings,
                x="Holding",
                y="XIRR (%)",
                color="Status",
                color_discrete_map={"Outperforming": "#10b981", "Underperforming": "#ef4444"},
                title="Holding-wise Performance Comparison",
                template="plotly_dark"
            )
            # Add horizontal line for benchmark
            fig_port.add_shape(
                type="line",
                x0=-0.5,
                y0=portfolio.get("benchmark_rate", 12.0),
                x1=len(holdings) - 0.5,
                y1=portfolio.get("benchmark_rate", 12.0),
                line=dict(color="Red", width=2, dash="dash"),
                name="Benchmark Index"
            )
            fig_port.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_family="Outfit"
            )
            st.plotly_chart(fig_port, use_container_width=True)
            
            st.markdown("#### Detailed Performance Data")
            st.dataframe(df_holdings, use_container_width=True)
        else:
            st.info("No stock or mutual fund holdings found in wallet.")
            
    # T4: ANOMALY ALERTS
    with tab_anom:
        st.subheader("Vigilant Forensic Account Insights")
        
        col_spikes, col_subs = st.columns(2)
        
        with col_spikes:
            st.markdown("#### 🚨 Anomalous Spending Spikes (Rolling Z-Score > 2.0)")
            spikes_list = anomalies.get("spending_spikes", [])
            if spikes_list:
                df_spikes = pd.DataFrame(spikes_list)
                st.dataframe(df_spikes[["date", "merchant", "amount", "category", "z_score"]], use_container_width=True)
                for s in spikes_list:
                    st.warning(f"**{s['merchant']}** spike: ₹{s['amount']:,} on {s['date']}. *{s['reason']}*")
            else:
                st.success("✅ No unusual spending spikes detected in recent transactions.")
                
        with col_subs:
            st.markdown("#### 🔄 Active recurring merchant subscriptions detected")
            subs_list = anomalies.get("subscriptions", [])
            if subs_list:
                df_subs = pd.DataFrame(subs_list)
                st.dataframe(df_subs[["merchant", "frequency", "average_amount", "confidence_score"]], use_container_width=True)
                st.info("💡 **Leakage Tip**: Check the subscriptions above. If you notice any unused or forgotten items (e.g. legacy software/channels), cancel them to stop financial leaks.")
            else:
                st.info("No recurring subscriptions detected.")
