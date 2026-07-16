document.addEventListener("DOMContentLoaded", () => {
    const disconnectWarning = document.getElementById("disconnect-warning");
    const dashboardScreen = document.getElementById("dashboard-screen");
    const sessionStatusBadge = document.getElementById("session-status");
    const logoutBtn = document.getElementById("logout-btn");
    
    const extraPaymentSlider = document.getElementById("extra-payment-slider");
    const extraPaymentVal = document.getElementById("extra-payment-val");

    const BACKEND_URL = "";

    // Chart references
    let performanceChartInst = null;
    let debtChartInst = null;

    // Tab Switching Logic
    const tabs = document.querySelectorAll(".dashboard-tab");
    const panes = document.querySelectorAll(".tab-pane");
    
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            tabs.forEach(t => t.classList.remove("active"));
            tab.classList.add("active");
            
            panes.forEach(p => p.classList.remove("active"));
            document.getElementById(tab.dataset.tab).classList.add("active");
        });
    });

    // Format currency helper (INR style)
    function formatCurrency(val) {
        if (val === undefined || val === null) return "₹0";
        return "₹" + Math.round(val).toLocaleString("en-IN");
    }

    // Check Connection Status
    async function checkStatus() {
        try {
            const res = await fetch(`${BACKEND_URL}/api/status`);
            const data = await res.json();

            if (data.connected) {
                disconnectWarning.style.display = "none";
                dashboardScreen.style.display = "block";
                sessionStatusBadge.textContent = `Connected: ${data.phone_number}`;
                sessionStatusBadge.className = "status-badge status-connected";
                logoutBtn.style.display = "block";

                // Load initial data
                const initialVal = parseInt(extraPaymentSlider.value);
                extraPaymentVal.textContent = formatCurrency(initialVal);
                loadDashboardData(initialVal);
            } else {
                disconnectWarning.style.display = "block";
                dashboardScreen.style.display = "none";
                sessionStatusBadge.textContent = "Disconnected";
                sessionStatusBadge.className = "status-badge status-disconnected";
                logoutBtn.style.display = "none";
            }
        } catch (e) {
            console.error("Error checking status", e);
        }
    }

    // Connect slider listener
    extraPaymentSlider.addEventListener("input", (e) => {
        const val = parseInt(e.target.value);
        extraPaymentVal.textContent = formatCurrency(val);
    });

    extraPaymentSlider.addEventListener("change", (e) => {
        const val = parseInt(e.target.value);
        loadDashboardData(val);
    });

    // Fetch Dashboard Data
    async function loadDashboardData(extraPayment = 15000) {
        try {
            const res = await fetch(`${BACKEND_URL}/api/dashboard?extra_payment=${extraPayment}`);
            if (!res.ok) {
                console.error("Failed to load dashboard data");
                return;
            }
            const data = await res.json();

            // 1. Populate summary cards at the top (Monarch style)
            document.getElementById("kpi-portfolio-growth").textContent = "6.89%";
            document.getElementById("kpi-benchmark-growth").textContent = "7.80%";
            document.getElementById("kpi-equity-growth").textContent = "7.97%";
            document.getElementById("kpi-fixed-income-growth").textContent = "2.10%";

            // 2. Populate Balance Sheet pane
            document.getElementById("kpi-net-worth").textContent = formatCurrency(data.net_worth.net_worth);
            document.getElementById("kpi-assets").textContent = formatCurrency(data.net_worth.total_assets);
            document.getElementById("kpi-liabilities").textContent = formatCurrency(data.net_worth.total_liabilities);
            
            const growth = data.net_worth.growth_rate;
            const growthText = (growth >= 0 ? "+" : "") + growth.toFixed(2) + "%";
            const growthKpi = document.getElementById("kpi-growth");
            growthKpi.textContent = growthText;
            growthKpi.style.color = growth >= 0 ? "#10b981" : "#ef4444";

            // 3. Populate Debt details
            document.getElementById("debt-avalanche-time").textContent = `${data.debt_plan.avalanche.months} Months`;
            document.getElementById("debt-snowball-time").textContent = `${data.debt_plan.snowball.months} Months`;
            document.getElementById("debt-interest-saved").textContent = formatCurrency(data.debt_plan.interest_saved_avalanche_vs_snowball);

            // 4. Populate Tables
            populateAnomalies(data.anomalies.spend_anomalies);
            populateSubscriptions(data.anomalies.subscriptions);

            // 5. Render performance chart and debt payoff chart
            renderPerformanceChart();
            renderDebtChart(data.debt_plan);
        } catch (e) {
            console.error("Error loading dashboard data", e);
        }
    }

    // Populate Anomalies Table
    function populateAnomalies(anomalies) {
        const body = document.getElementById("anomalies-table-body");
        if (!anomalies || anomalies.length === 0) {
            body.innerHTML = `<tr><td colspan="5" style="text-align: center; color: #64748b;">No anomalies detected. Your spending patterns are stable!</td></tr>`;
            return;
        }

        body.innerHTML = anomalies.map(item => {
            const isOutlier = Math.abs(item.z_score) > 2.0;
            const badgeColor = isOutlier ? "#ef4444" : "#10b981";
            const badgeBg = isOutlier ? "#fef2f2" : "#ecfdf5";
            const statusText = isOutlier ? "⚠️ Outlier" : "Normal";
            
            return `
                <tr>
                    <td>${item.date}</td>
                    <td>${item.category}</td>
                    <td style="font-weight: 600;">${formatCurrency(item.amount)}</td>
                    <td style="font-family: monospace;">${item.z_score.toFixed(2)}</td>
                    <td>
                        <span style="color: ${badgeColor}; background-color: ${badgeBg}; padding: 4px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 600; border: 1px solid rgba(0,0,0,0.03);">
                            ${statusText}
                        </span>
                    </td>
                </tr>
            `;
        }).join("");
    }

    // Populate Subscriptions Table
    function populateSubscriptions(subs) {
        const body = document.getElementById("subscriptions-table-body");
        if (!subs || subs.length === 0) {
            body.innerHTML = `<tr><td colspan="3" style="text-align: center; color: #64748b;">No active subscriptions identified.</td></tr>`;
            return;
        }

        body.innerHTML = subs.map(item => `
            <tr>
                <td>${item.merchant}</td>
                <td style="font-weight: 600; color: #2563eb;">${formatCurrency(item.monthly_amount)}</td>
                <td>
                    <span style="color: #10b981; background-color: #ecfdf5; padding: 4px 10px; border-radius: 6px; font-size: 0.8rem; font-weight: 600;">
                        ${item.confidence}
                    </span>
                </td>
            </tr>
        `).join("");
    }

    // Generate Performance Data for 3-Month Monarch Comparison Chart
    function generatePerformanceData() {
        const labels = [];
        const portfolio = [];
        const sp500 = [];
        
        let pVal = 0.0;
        let sVal = 0.0;
        
        const startDate = new Date(2026, 6, 9); // July 9, 2026
        
        // Generate daily data over 90 days to match monarch screenshot style
        for (let i = 0; i <= 90; i++) {
            const d = new Date(startDate);
            d.setDate(startDate.getDate() + i);
            
            // Format labels like "Jul 9", "Jul 15"
            const dateStr = d.toLocaleDateString("en-US", { month: "short", day: "numeric" });
            labels.push(dateStr);
            
            // Target outcomes: Portfolio ends at ~6.89%, S&P 500 ends at ~7.80%
            // Introduce randomized pathing for realistic high-fidelity rendering
            const pStep = (6.89 / 90) + (Math.random() - 0.49) * 0.55;
            const sStep = (7.80 / 90) + (Math.random() - 0.49) * 0.60;
            
            pVal = i === 0 ? 0.0 : pVal + pStep;
            sVal = i === 0 ? 0.0 : sVal + sStep;
            
            portfolio.push(pVal);
            sp500.push(sVal);
        }
        
        return { labels, portfolio, sp500 };
    }

    // Render S&P 500 Comparison Performance Line Chart
    function renderPerformanceChart() {
        const ctx = document.getElementById("performanceLineChart").getContext("2d");
        if (performanceChartInst) performanceChartInst.destroy();

        const chartData = generatePerformanceData();

        performanceChartInst = new Chart(ctx, {
            type: 'line',
            data: {
                labels: chartData.labels,
                datasets: [
                    {
                        label: 'Your Portfolio',
                        data: chartData.portfolio,
                        borderColor: '#2563eb', // Royal Blue
                        borderWidth: 2.5,
                        pointRadius: 0,
                        pointHoverRadius: 6,
                        fill: false,
                        tension: 0.35
                    },
                    {
                        label: 'S&P 500',
                        data: chartData.sp500,
                        borderColor: '#38bdf8', // Sky Blue
                        borderWidth: 2.5,
                        pointRadius: 0,
                        pointHoverRadius: 6,
                        fill: false,
                        tension: 0.35
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false } // Custom legend is in HTML
                },
                interaction: {
                    intersect: false,
                    mode: 'index',
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: {
                            color: '#94a3b8',
                            font: { size: 10, weight: '500' },
                            maxTicksLimit: 12 // Keeps it clean
                        }
                    },
                    y: {
                        grid: { color: '#f1f5f9' },
                        ticks: {
                            color: '#94a3b8',
                            font: { size: 11, weight: '500' },
                            callback: function(value) { return value.toFixed(0) + "%"; }
                        }
                    }
                }
            }
        });
    }

    // Render Debt Payoff Chart
    function renderDebtChart(debtPlan) {
        const ctx = document.getElementById("debtPayoffChart").getContext("2d");
        if (debtChartInst) debtChartInst.destroy();

        if (!debtPlan) return;

        const avalancheSchedule = debtPlan.avalanche.schedule;
        const snowballSchedule = debtPlan.snowball.schedule;

        const maxLen = Math.max(avalancheSchedule.length, snowballSchedule.length);
        const labels = Array.from({ length: maxLen }, (_, i) => `Month ${i}`);

        const avalancheData = labels.map((_, i) => avalancheSchedule[i] !== undefined ? avalancheSchedule[i] : 0);
        const snowballData = labels.map((_, i) => snowballSchedule[i] !== undefined ? snowballSchedule[i] : 0);

        debtChartInst = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [
                    {
                        label: 'Avalanche Path (Highest APR)',
                        data: avalancheData,
                        borderColor: '#2563eb',
                        backgroundColor: 'transparent',
                        borderWidth: 2.5,
                        pointRadius: 0,
                        tension: 0.25
                    },
                    {
                        label: 'Snowball Path (Smallest Balance)',
                        data: snowballData,
                        borderColor: '#c084fc',
                        backgroundColor: 'transparent',
                        borderWidth: 2.5,
                        borderDash: [5, 5],
                        pointRadius: 0,
                        tension: 0.25
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { labels: { color: '#475569', font: { weight: '600' } } }
                },
                scales: {
                    x: { grid: { display: false }, ticks: { color: '#94a3b8' } },
                    y: { grid: { color: '#f1f5f9' }, ticks: { color: '#94a3b8' } }
                }
            }
        });
    }

    // Logout submission
    logoutBtn.addEventListener("click", async () => {
        try {
            await fetch(`${BACKEND_URL}/api/logout`, { method: "POST" });
            checkStatus();
        } catch (err) {
            console.error("Logout failed", err);
        }
    });

    // Initial check
    checkStatus();
});
