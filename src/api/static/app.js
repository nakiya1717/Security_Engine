const API_BASE = "http://127.0.0.1:5000";

// State
let dashboardData = {};
let incidentsData = [];
let alertsData = [];
let incidentPage = 1;
let alertPage = 1;
const LIMIT = 10;

// DOM Elements
const loadingOverlay = document.getElementById("loading");
const navItems = document.querySelectorAll(".nav-item");
const views = document.querySelectorAll(".view");
const pageTitle = document.getElementById("page-title");
const refreshBtn = document.getElementById("refresh-btn");
const modal = document.getElementById("json-modal");
const modalClose = document.getElementById("close-modal");
const jsonDisplay = document.getElementById("json-display");

// Init
document.addEventListener("DOMContentLoaded", () => {
    setupNavigation();
    setupFilters();
    setupPagination();

    refreshBtn.addEventListener("click", () => {
        incidentPage = 1;
        alertPage = 1;
        loadAllData();
    });

    modalClose.addEventListener("click", () => modal.classList.add("hidden"));
    modal.addEventListener("click", (e) => {
        if (e.target === modal) modal.classList.add("hidden");
    });

    // Initial Load
    loadAllData();
});

// Navigation Logic
function setupNavigation() {
    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();

            // Remove active class from all
            navItems.forEach(nav => nav.classList.remove("active"));
            views.forEach(view => view.classList.remove("active"));

            // Add active class to clicked
            item.classList.add("active");

            // Show corresponding view
            const target = item.getAttribute("data-target");
            document.getElementById(`view-${target}`).classList.add("active");

            // Update Title
            const titles = {
                dashboard: "Dashboard Overview",
                incidents: "Incidents Queue",
                alerts: "Raw Alerts Stream"
            };
            pageTitle.textContent = titles[target];
        });
    });
}

function setupFilters() {
    document.getElementById("filter-incidents-btn").addEventListener("click", () => {
        incidentPage = 1;
        fetchIncidents();
    });
    document.getElementById("filter-alerts-btn").addEventListener("click", () => {
        alertPage = 1;
        fetchAlerts();
    });
}

function setupPagination() {
    document.getElementById("prev-incidents").addEventListener("click", () => {
        if (incidentPage > 1) { incidentPage--; fetchIncidents(); }
    });
    document.getElementById("next-incidents").addEventListener("click", () => {
        incidentPage++; fetchIncidents();
    });

    document.getElementById("prev-alerts").addEventListener("click", () => {
        if (alertPage > 1) { alertPage--; fetchAlerts(); }
    });
    document.getElementById("next-alerts").addEventListener("click", () => {
        alertPage++; fetchAlerts();
    });
}

// Data Fetching
async function loadAllData() {
    showLoading(true);
    await Promise.all([
        fetchMetrics(),
        fetchIncidents(),
        fetchAlerts()
    ]);
    showLoading(false);
}

function showLoading(show) {
    if (show) loadingOverlay.classList.remove("hidden");
    else loadingOverlay.classList.add("hidden");
}

async function fetchMetrics() {
    try {
        const res = await fetch(`${API_BASE}/dashboard/metrics`);
        const data = await res.json();
        renderDashboard(data);
    } catch (e) {
        console.error("Failed to fetch metrics", e);
    }
}

async function fetchIncidents() {
    try {
        const threshold = document.getElementById("incident-score-filter").value;
        let url = `${API_BASE}/incidents?page=${incidentPage}&limit=${LIMIT}`;
        if (threshold) url += `&risk_score_threshold=${threshold}`;

        const res = await fetch(url);
        const data = await res.json();
        renderIncidents(data.data);

        // Update metric just in case
        document.getElementById("val-open-incidents").textContent = data.data.filter(i => i.status === "open").length || 0;

        // Update pagination UI
        document.getElementById("page-incidents").textContent = `Page ${incidentPage}`;
        document.getElementById("prev-incidents").disabled = incidentPage === 1;
        document.getElementById("next-incidents").disabled = data.data.length < LIMIT;
    } catch (e) {
        console.error("Failed to fetch incidents", e);
    }
}

async function fetchAlerts() {
    try {
        const severity = document.getElementById("alert-severity-filter").value;
        let url = `${API_BASE}/alerts?page=${alertPage}&limit=${LIMIT}`;
        if (severity) url += `&severity=${severity}`;

        const res = await fetch(url);
        const data = await res.json();
        renderAlerts(data.data);

        // Update pagination UI
        document.getElementById("page-alerts").textContent = `Page ${alertPage}`;
        document.getElementById("prev-alerts").disabled = alertPage === 1;
        document.getElementById("next-alerts").disabled = data.data.length < LIMIT;
    } catch (e) {
        console.error("Failed to fetch alerts", e);
    }
}

// Rendering Logic
function renderDashboard(data) {
    // Update KPI Cards
    document.getElementById("val-total-events").textContent = data.total_events || 0;
    document.getElementById("val-total-alerts").textContent = data.total_alerts || 0;

    // Render Bars
    const chartContainer = document.getElementById("alerts-rule-chart");
    chartContainer.innerHTML = "";

    // Find max for percentage
    const maxAlerts = Math.max(...Object.values(data.alerts_by_rule || {}), 1);

    Object.entries(data.alerts_by_rule || {}).forEach(([rule, count]) => {
        const percentage = (count / maxAlerts) * 100;
        const html = `
            <div class="rule-bar-row">
                <div class="rule-bar-meta">
                    <span style="color: var(--text-primary); font-weight: 500;">${rule}</span>
                    <span style="color: var(--text-secondary);">${count} Alerts</span>
                </div>
                <div class="rule-bar-bg">
                    <div class="rule-bar-fill" style="width: ${percentage}%"></div>
                </div>
            </div>
        `;
        chartContainer.insertAdjacentHTML("beforeend", html);
    });

    // Render Top Users
    const userList = document.getElementById("top-users-list");
    userList.innerHTML = "";

    (data.top_5_users_by_alert_count || []).forEach(u => {
        const html = `
            <li class="user-item">
                <div class="user-info">
                    <div class="avatar">${u.user.charAt(0).toUpperCase()}</div>
                    <div class="user-details">
                        <h4>${u.user}</h4>
                        <p>High Risk Actor</p>
                    </div>
                </div>
                <span class="badge">${u.alert_count} Alerts</span>
            </li>
        `;
        userList.insertAdjacentHTML("beforeend", html);
    });
}

function renderIncidents(incidents) {
    const tbody = document.getElementById("incidents-table-body");
    tbody.innerHTML = "";

    incidents.forEach(inc => {
        const date = new Date(inc.created_at).toLocaleString();

        const tr = document.createElement("tr");
        tr.className = "clickable-row";
        tr.innerHTML = `
            <td style="font-family: monospace; color: var(--accent-blue);">${inc.incident_id.substring(0, 8)}...</td>
            <td><span class="severity-tag severity-Medium">${inc.status.toUpperCase()}</span></td>
            <td><strong>${inc.risk_score}</strong></td>
            <td>${inc.alerts ? inc.alerts.length : 0}</td>
            <td>${date}</td>
        `;

        tr.addEventListener("click", () => {
            jsonDisplay.textContent = JSON.stringify(inc, null, 2);
            modal.classList.remove("hidden");
        });

        tbody.appendChild(tr);
    });
}

function renderAlerts(alerts) {
    const tbody = document.getElementById("alerts-table-body");
    tbody.innerHTML = "";

    alerts.forEach(alert => {
        const date = new Date(alert.first_seen).toLocaleString();

        const tr = document.createElement("tr");
        tr.className = "clickable-row";
        tr.innerHTML = `
            <td><strong>${alert.rule_name}</strong></td>
            <td><span class="severity-tag severity-${alert.severity}">${alert.severity}</span></td>
            <td>${alert.user || "N/A"}</td>
            <td style="font-family: monospace;">${alert.source_ip || "N/A"}</td>
            <td>${date}</td>
            <td>${alert.event_count || 1} Events</td>
        `;

        tr.addEventListener("click", () => {
            jsonDisplay.textContent = JSON.stringify(alert, null, 2);
            modal.classList.remove("hidden");
        });

        tbody.appendChild(tr);
    });
}
