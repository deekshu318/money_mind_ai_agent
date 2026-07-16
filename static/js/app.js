document.addEventListener("DOMContentLoaded", () => {
    const connectScreen = document.getElementById("connect-screen");
    const chatScreen = document.getElementById("chat-screen");
    const connectForm = document.getElementById("connect-form");
    const phoneNumberInput = document.getElementById("phone-number");
    const passcodeInput = document.getElementById("passcode");
    const sessionStatusBadge = document.getElementById("session-status");
    const logoutBtn = document.getElementById("logout-btn");
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatHistory = document.getElementById("chat-history");
    const alertsContainer = document.getElementById("alerts-container");

    const BACKEND_URL = ""; // Relative path matches FastAPI server direct mount

    // Check Connection Status
    async function checkStatus() {
        try {
            const res = await fetch(`${BACKEND_URL}/api/status`);
            const data = await res.json();

            if (data.connected) {
                // Connected State
                connectScreen.style.display = "none";
                chatScreen.style.display = "flex";
                sessionStatusBadge.textContent = `Connected: ${data.phone_number}`;
                sessionStatusBadge.className = "status-badge status-connected";
                logoutBtn.style.display = "block";

                // Load proactive alerts if not loaded yet
                loadProactiveAlerts();
            } else {
                // Disconnected State
                connectScreen.style.display = "block";
                chatScreen.style.display = "none";
                sessionStatusBadge.textContent = "Disconnected";
                sessionStatusBadge.className = "status-badge status-disconnected";
                logoutBtn.style.display = "none";
            }
        } catch (e) {
            console.error("Error checking connection status", e);
        }
    }

    // Connect form submission
    connectForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const phone = phoneNumberInput.value.trim();
        const passcode = passcodeInput.value.trim();

        if (!phone) return;

        try {
            const res = await fetch(`${BACKEND_URL}/api/connect`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ phone_number: phone })
            });

            if (res.ok) {
                phoneNumberInput.value = "";
                passcodeInput.value = "";
                await checkStatus();
            } else {
                alert("Failed to establish secure connection. Please verify your credentials.");
            }
        } catch (err) {
            console.error("Connection error", err);
            alert("Connection error. Ensure the FastAPI backend is running.");
        }
    });

    // Logout submission
    logoutBtn.addEventListener("click", async () => {
        try {
            await fetch(`${BACKEND_URL}/api/logout`, { method: "POST" });
            chatHistory.innerHTML = `
                <div class="message-bubble message-assistant">
                    <span class="agent-tag">Twin Orchestrator</span>
                    <p>Welcome! I'm your FinTwin Orchestrator. I coordinate specialist agents (Net Worth, Goals, Debt, Portfolio, Anomalies, and Surplus Cash) to audit your finances. How can I help you today?</p>
                </div>
            `;
            alertsContainer.innerHTML = "";
            await checkStatus();
        } catch (err) {
            console.error("Logout failed", err);
        }
    });

    // Simple Markdown parsing helper
    function parseMarkdown(text) {
        if (!text) return "";
        let html = text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            // Bold (**text**)
            .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
            // Italic (*text*)
            .replace(/\*(.*?)\*/g, "<em>$1</em>")
            // Code block
            .replace(/`(.*?)`/g, "<code>$1</code>")
            // Newlines
            .replace(/\n/g, "<br>");
        return html;
    }

    // Chat form submission
    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const msg = chatInput.value.trim();
        if (!msg) return;

        // Render User Message
        appendMessage("You", msg, "user");
        chatInput.value = "";

        // Render loading state for assistant
        const loadingId = appendMessage("Twin Orchestrator", "Thinking...", "assistant", null, true);

        try {
            const res = await fetch(`${BACKEND_URL}/api/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: msg })
            });

            const data = await res.json();
            
            // Remove loading indicator
            const loadingBubble = document.getElementById(loadingId);
            if (loadingBubble) loadingBubble.remove();

            if (res.ok) {
                appendMessage(data.agent || "Twin Orchestrator", data.reply, "assistant", data.data_used);
            } else {
                appendMessage("Error Agent", `Error processing chat: ${data.detail || "Unknown error"}`, "assistant");
            }
        } catch (err) {
            console.error("Chat error", err);
            const loadingBubble = document.getElementById(loadingId);
            if (loadingBubble) loadingBubble.remove();
            appendMessage("System Alert", "Could not connect to the backend API.", "assistant");
        }
    });

    // Helper to append messages to history
    function appendMessage(agentName, text, sender, dataUsed = null, isLoading = false) {
        const msgId = "msg-" + Date.now() + Math.random().toString(36).substr(2, 9);
        const bubble = document.createElement("div");
        bubble.id = msgId;
        bubble.className = `message-bubble message-${sender}`;

        let innerHTML = "";
        if (sender === "assistant") {
            innerHTML += `<span class="agent-tag">${agentName}</span>`;
        }

        innerHTML += `<div style="word-break: break-word;">${parseMarkdown(text)}</div>`;

        // If there's structured data, add disclosure
        if (dataUsed && Object.keys(dataUsed).length > 0) {
            const toggleId = "toggle-" + msgId;
            const contentId = "content-" + msgId;
            innerHTML += `
                <div class="data-used-details">
                    <div class="data-used-toggle" onclick="toggleDataDisclosure('${contentId}')">
                        🔍 What data was used to answer this?
                    </div>
                    <pre id="${contentId}" class="data-used-content">${JSON.stringify(dataUsed, null, 2)}</pre>
                </div>
            `;
        }

        bubble.innerHTML = innerHTML;
        chatHistory.appendChild(bubble);
        chatHistory.scrollTop = chatHistory.scrollHeight;

        return msgId;
    }

    // Global toggle function
    window.toggleDataDisclosure = function(id) {
        const pre = document.getElementById(id);
        if (pre) {
            pre.style.display = pre.style.display === "block" ? "none" : "block";
        }
    };

    // Load Proactive Alerts at top
    async function loadProactiveAlerts() {
        try {
            const res = await fetch(`${BACKEND_URL}/api/insights/computed`);
            if (res.status === 400) return; // session not connected yet
            const insights = await res.json();

            alertsContainer.innerHTML = "";

            // Check if user has high cash surplus
            const netWorth = insights.net_worth_trend;
            if (netWorth && netWorth.asset_breakdown && netWorth.asset_breakdown.bank_balances > 100000) {
                const bal = netWorth.asset_breakdown.bank_balances;
                const alertCard = document.createElement("div");
                alertCard.className = "alert-card alert-info";
                alertCard.innerHTML = `
                    <h4 style="font-weight: 700; margin-bottom: 4px;">💡 Cash Surplus Warning</h4>
                    <p style="font-size: 0.9rem; color: #475569;">
                        You have **₹${bal.toLocaleString()}** sitting idle in bank balances earning minimal interest. 
                        Ask the chat: *"I have 2 lakhs, what can I do with it?"* for optimized allocation strategies.
                    </p>
                `;
                // Format bold markdown inside alert
                alertCard.innerHTML = alertCard.innerHTML.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
                alertsContainer.appendChild(alertCard);
            }

            // Check if toxic debts are present
            const debt = insights.debt_payoff_plan;
            if (debt && debt.toxic_debts && debt.toxic_debts.length > 0) {
                const totalToxic = debt.toxic_debts.reduce((sum, d) => sum + d.balance, 0);
                const alertCard = document.createElement("div");
                alertCard.className = "alert-card";
                alertCard.innerHTML = `
                    <h4 style="font-weight: 700; margin-bottom: 4px; color: #c2410c;">⚠️ Toxic Debt Warning</h4>
                    <p style="font-size: 0.9rem; color: #475569;">
                        You are carrying high-interest debt totaling **₹${totalToxic.toLocaleString()}** (accumulating up to 42% APR). 
                        Consider allocating surplus cash on the dashboard or asking the chat: *"How should I optimize my credit card debts?"*.
                    </p>
                `;
                alertCard.innerHTML = alertCard.innerHTML.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
                alertsContainer.appendChild(alertCard);
            }
        } catch (e) {
            console.error("Error prefetching proactive insights", e);
        }
    }

    // Initial check
    checkStatus();
});
