// ShieldGuard AI - Client Side Controller

document.addEventListener("DOMContentLoaded", () => {
    // API base URL configuration (empty for relative serving, handles CORS if opened locally)
    const API_BASE = "";

    // DOM Elements - Status and Stats
    const apiModeBadge = document.getElementById("api-mode");
    const totalCountEl = document.getElementById("total-count");
    const spamCountEl = document.getElementById("spam-count");
    const spamPctEl = document.getElementById("spam-pct");
    const legitCountEl = document.getElementById("legit-count");
    const legitPctEl = document.getElementById("legit-pct");
    const avgLatencyEl = document.getElementById("avg-latency");

    // DOM Elements - Classifier Input & Outputs
    const messageInput = document.getElementById("message-input");
    const btnClearInput = document.getElementById("btn-clear-input");
    const btnClassify = document.getElementById("btn-classify");
    const classifySpinner = document.getElementById("classify-spinner");
    const singleResultBox = document.getElementById("single-result-box");
    const resultBadge = document.getElementById("result-badge");
    const resultLatency = document.getElementById("result-latency");
    const resultTimestamp = document.getElementById("result-timestamp");
    const resultMessage = document.getElementById("result-message");

    // DOM Elements - Logs & History
    const historyTableBody = document.getElementById("history-table-body");
    const btnClearHistory = document.getElementById("btn-clear-history");
    const btnRefreshHistory = document.getElementById("btn-refresh-history");
    const showingCountEl = document.getElementById("showing-count");
    
    // Filters
    const filterAll = document.getElementById("filter-all");
    const filterSpam = document.getElementById("filter-spam");
    const filterLegit = document.getElementById("filter-legit");
    const filterErrors = document.getElementById("filter-errors");

    // Presets
    const presetCards = document.querySelectorAll(".preset-card");

    // Active state tracker
    let activeFilter = ""; // "": All, "SPAM": Spam, "NOT_SPAM": Legit, "ERROR": Errors

    // --- Core Functions ---

    /**
     * Initial startup check to establish backend connection status.
     */
    async function checkApiStatus() {
        try {
            const response = await fetch(`${API_BASE}/api/status`);
            if (response.ok) {
                const data = await response.json();
                apiModeBadge.textContent = data.mode;
                if (data.is_mock) {
                    apiModeBadge.className = "font-semibold text-yellow-400";
                    apiModeBadge.title = "Configure your OPENAI_API_KEY in the .env file to enable GPT-4o Mini.";
                } else {
                    apiModeBadge.className = "font-semibold text-brand-300";
                }
            } else {
                apiModeBadge.textContent = "Offline Response Error";
                apiModeBadge.className = "font-semibold text-rose-500";
            }
        } catch (err) {
            console.error("API Status check failed:", err);
            apiModeBadge.textContent = "Connection Refused";
            apiModeBadge.className = "font-semibold text-rose-500";
        }
    }

    /**
     * Fetch statistical aggregations.
     */
    async function fetchStats() {
        try {
            const response = await fetch(`${API_BASE}/api/stats`);
            if (response.ok) {
                const data = await response.json();
                totalCountEl.textContent = data.total_count;
                spamCountEl.textContent = data.spam_count;
                legitCountEl.textContent = data.not_spam_count;
                
                // Calculate percentages safely
                if (data.total_count > 0) {
                    const spamPct = Math.round((data.spam_count / data.total_count) * 100);
                    const legitPct = Math.round((data.not_spam_count / data.total_count) * 100);
                    spamPctEl.textContent = `${spamPct}%`;
                    legitPctEl.textContent = `${legitPct}%`;
                } else {
                    spamPctEl.textContent = "0%";
                    legitPctEl.textContent = "0%";
                }

                avgLatencyEl.textContent = `${data.avg_response_time_ms} ms`;
            }
        } catch (err) {
            console.error("Failed to fetch stats:", err);
        }
    }

    /**
     * Fetch and update audit history logs.
     */
    async function fetchHistory() {
        try {
            let url = `${API_BASE}/api/history?limit=50`;
            if (activeFilter) {
                url += `&classification=${activeFilter}`;
            }

            const response = await fetch(url);
            if (response.ok) {
                const data = await response.json();
                showingCountEl.textContent = data.length;
                renderHistoryTable(data);
            } else {
                historyTableBody.innerHTML = `
                    <tr>
                        <td colspan="5" class="py-6 text-center text-rose-400 text-xs">
                            Failed to retrieve logs from backend.
                        </td>
                    </tr>
                `;
            }
        } catch (err) {
            console.error("Failed to fetch history:", err);
            historyTableBody.innerHTML = `
                <tr>
                    <td colspan="5" class="py-6 text-center text-rose-500 text-xs font-semibold">
                        Unable to connect to FastAPI server. Ensure the server is active.
                    </td>
                </tr>
            `;
        }
    }

    /**
     * Render the fetched log entries into the table.
     */
    function renderHistoryTable(logs) {
        if (logs.length === 0) {
            historyTableBody.innerHTML = `
                <tr>
                    <td colspan="5" class="py-8 text-center text-slate-500 text-xs italic">
                        No logs recorded for this category yet.
                    </td>
                </tr>
            `;
            return;
        }

        historyTableBody.innerHTML = logs.map(log => {
            const timeFormatted = new Date(log.created_at).toLocaleString();
            const hasError = log.error_message !== null;
            
            // Latency styling
            const latencyStr = log.response_time_ms !== null ? `${log.response_time_ms} ms` : "-";
            
            // Badge style and text
            let badgeHtml = "";
            let statusHtml = "";
            
            if (hasError) {
                badgeHtml = `<span class="bg-yellow-500/10 text-yellow-400 border border-yellow-500/20 px-2.5 py-0.5 rounded-lg text-xs font-semibold uppercase tracking-wider">ERROR</span>`;
                statusHtml = `<span class="text-rose-400 font-medium text-xs cursor-help" title="${escapeHtml(log.error_message)}">Failed</span>`;
            } else if (log.classification === "SPAM") {
                badgeHtml = `<span class="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2.5 py-0.5 rounded-lg text-xs font-semibold uppercase tracking-wider shadow-neon-rose">SPAM</span>`;
                statusHtml = `<span class="text-emerald-400 font-medium text-xs">Logged</span>`;
            } else {
                badgeHtml = `<span class="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2.5 py-0.5 rounded-lg text-xs font-semibold uppercase tracking-wider shadow-neon-emerald">NOT_SPAM</span>`;
                statusHtml = `<span class="text-emerald-400 font-medium text-xs">Logged</span>`;
            }

            return `
                <tr class="hover:bg-white/[0.02] transition-colors border-b border-white/5">
                    <td class="py-3.5 px-4 text-xs text-slate-400 whitespace-nowrap">${timeFormatted}</td>
                    <td class="py-3.5 px-4 text-xs text-slate-200 font-light max-w-md truncate" title="${escapeHtml(log.message_text)}">
                        ${escapeHtml(log.message_text)}
                    </td>
                    <td class="py-3.5 px-4">${badgeHtml}</td>
                    <td class="py-3.5 px-4 text-xs font-mono text-slate-400">${latencyStr}</td>
                    <td class="py-3.5 px-4 text-right">${statusHtml}</td>
                </tr>
            `;
        }).join("");
    }

    // Helper: Escape HTML strings to guard against XSS injection
    function escapeHtml(str) {
        if (!str) return "";
        return str
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // --- Content Classification Logic ---
    btnClassify.addEventListener("click", async () => {
        const text = messageInput.value.trim();
        if (!text) {
            alert("Please input some text to analyze first.");
            return;
        }

        // Set Loading state
        btnClassify.disabled = true;
        classifySpinner.classList.remove("hidden");
        singleResultBox.classList.add("hidden");

        try {
            const response = await fetch(`${API_BASE}/api/classify`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text })
            });

            if (response.ok) {
                const data = await response.json();
                
                // Show Result Details
                resultMessage.textContent = `"${data.message_text}"`;
                resultLatency.textContent = `${data.response_time_ms} ms`;
                resultTimestamp.textContent = new Date(data.created_at).toLocaleTimeString();
                
                if (data.classification === "SPAM") {
                    resultBadge.textContent = "SPAM";
                    resultBadge.className = "px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-rose-500/10 text-rose-400 border border-rose-500/20 shadow-neon-rose";
                    singleResultBox.className = "mt-4 rounded-xl p-5 border border-rose-500/20 bg-rose-500/[0.02] transition-all animate-fade-in";
                } else {
                    resultBadge.textContent = "NOT_SPAM";
                    resultBadge.className = "px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 shadow-neon-emerald";
                    singleResultBox.className = "mt-4 rounded-xl p-5 border border-emerald-500/20 bg-emerald-500/[0.02] transition-all animate-fade-in";
                }
                
                singleResultBox.classList.remove("hidden");
            } else {
                // Parse error details
                const errorData = await response.json();
                alert(`Error: ${errorData.detail || "Server failed to process request."}`);
            }
        } catch (err) {
            alert(`Network Error: ${err.message}. Make sure backend is running.`);
        } finally {
            btnClassify.disabled = false;
            classifySpinner.classList.add("hidden");
            // Refresh stats and history list
            fetchStats();
            fetchHistory();
        }
    });

    btnClearInput.addEventListener("click", () => {
        messageInput.value = "";
        singleResultBox.classList.add("hidden");
    });

    // --- Preset Click Controls ---
    presetCards.forEach(card => {
        card.addEventListener("click", () => {
            const sampleText = card.getAttribute("data-text");
            messageInput.value = sampleText;
            
            singleResultBox.classList.add("hidden");
            
            // Highlight text input area
            messageInput.focus();
        });
    });

    // --- History Filter System ---
    function updateFilterButtons(activeBtn) {
        // Reset styles for all
        [filterAll, filterSpam, filterLegit, filterErrors].forEach(btn => {
            btn.className = "text-xs font-medium px-3 py-1.5 rounded-lg text-slate-400 hover:text-white transition-all";
        });
        // Set selected style
        activeBtn.className = "text-xs font-medium px-3 py-1.5 rounded-lg bg-brand-500 text-white transition-all shadow-lg shadow-brand-500/10";
    }

    filterAll.addEventListener("click", () => {
        activeFilter = "";
        updateFilterButtons(filterAll);
        fetchHistory();
    });

    filterSpam.addEventListener("click", () => {
        activeFilter = "SPAM";
        updateFilterButtons(filterSpam);
        fetchHistory();
    });

    filterLegit.addEventListener("click", () => {
        activeFilter = "NOT_SPAM";
        updateFilterButtons(filterLegit);
        fetchHistory();
    });

    filterErrors.addEventListener("click", () => {
        activeFilter = "ERROR";
        updateFilterButtons(filterErrors);
        fetchHistory();
    });

    // Refresh history log manually
    btnRefreshHistory.addEventListener("click", () => {
        fetchHistory();
        fetchStats();
    });

    // Clear Database Logs Action
    btnClearHistory.addEventListener("click", async () => {
        const confirmClear = confirm("Are you sure you want to delete all logged records in the SQLite database?");
        if (!confirmClear) return;

        try {
            const response = await fetch(`${API_BASE}/api/history`, { method: "DELETE" });
            if (response.ok) {
                // Reset views
                fetchStats();
                fetchHistory();
                singleResultBox.classList.add("hidden");
            } else {
                alert("Failed to delete database records.");
            }
        } catch (err) {
            alert(`Connection error: ${err.message}`);
        }
    });

    // --- Startup Init Calls ---
    checkApiStatus();
    fetchStats();
    fetchHistory();
});
