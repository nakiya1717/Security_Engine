const API_BASE = "http://127.0.0.1:5000";

// State
let dashboardData = {};
let incidentsData = [];
let alertsData = [];
let recentEvents = [];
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
const toast = document.getElementById("toast");

// Init
document.addEventListener("DOMContentLoaded", () => {
    setupNavigation();
    setupFilters();
    setupPagination();
    setupTabs();
    setupForms();
    setupAutoFillAndContext();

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

// ─────────────────────────────────────────────────────────────────────────────
// Navigation
// ─────────────────────────────────────────────────────────────────────────────

function setupNavigation() {
    navItems.forEach(item => {
        item.addEventListener("click", (e) => {
            e.preventDefault();

            navItems.forEach(nav => nav.classList.remove("active"));
            views.forEach(view => { view.classList.remove("active"); view.classList.add("hidden"); });

            item.classList.add("active");

            const target = item.getAttribute("data-target");
            const targetView = document.getElementById(`view-${target}`);
            if (targetView) {
                targetView.classList.remove("hidden");
                targetView.classList.add("active");
            }

            const titles = {
                dashboard: "Dashboard Overview",
                incidents: "Incidents Queue",
                alerts: "Raw Alerts Stream",
                "add-data": "Inject Data into PostgreSQL"
            };
            pageTitle.textContent = titles[target] || target;
        });
    });
}

// ─────────────────────────────────────────────────────────────────────────────
// Filters & Pagination
// ─────────────────────────────────────────────────────────────────────────────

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

// ─────────────────────────────────────────────────────────────────────────────
// Tab Switching (Add Data view)
// ─────────────────────────────────────────────────────────────────────────────

function setupTabs() {
    const tabBtns = document.querySelectorAll(".tab-btn");
    const tabContents = document.querySelectorAll(".tab-content");

    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            tabContents.forEach(t => { t.classList.remove("active"); t.classList.add("hidden"); });

            btn.classList.add("active");
            const targetId = btn.getAttribute("data-tab");
            const target = document.getElementById(targetId);
            if (target) { target.classList.remove("hidden"); target.classList.add("active"); }
        });
    });
}

// ─────────────────────────────────────────────────────────────────────────────
// Toast Notification
// ─────────────────────────────────────────────────────────────────────────────

function showToast(message, type = "success") {
    toast.textContent = message;
    toast.className = `toast toast-${type}`;
    toast.classList.remove("hidden");

    setTimeout(() => {
        toast.classList.add("hidden");
    }, 4000);
}

// ─────────────────────────────────────────────────────────────────────────────
// Form Submission — Data Injection
// ─────────────────────────────────────────────────────────────────────────────

function formToJSON(form) {
    const data = {};
    new FormData(form).forEach((value, key) => {
        if (value !== "") data[key] = value;
    });
    return data;
}

async function postData(endpoint, payload, btn) {
    btn.disabled = true;
    btn.textContent = "Saving...";
    try {
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        const result = await res.json();

        if (res.ok && result.success) {
            showToast(`✅ Saved successfully! ID: ${result.event_id || result.alert_id || result.incident_id || result.username}`, "success");
            return true;
        } else {
            showToast(`❌ Error: ${result.error || "Unknown error"}`, "error");
            return false;
        }
    } catch (err) {
        showToast(`❌ Network error: ${err.message}`, "error");
        return false;
    } finally {
        btn.disabled = false;
        btn.textContent = btn.getAttribute("data-label") || "💾 Save";
    }
}

function setupForms() {
    const formEvent = document.getElementById("form-event");
    const btnEvent = formEvent.querySelector("button[type=submit]");
    btnEvent.setAttribute("data-label", btnEvent.textContent);
    formEvent.addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = formToJSON(formEvent);
        if (data.timestamp) data.timestamp = new Date(data.timestamp).toISOString();
        const ok = await postData("/events", data, btnEvent);
        if (ok) { formEvent.reset(); loadAllData(); }
    });

    const formAlert = document.getElementById("form-alert");
    const btnAlert = formAlert.querySelector("button[type=submit]");
    btnAlert.setAttribute("data-label", btnAlert.textContent);
    formAlert.addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = formToJSON(formAlert);
        if (data.first_seen) data.first_seen = new Date(data.first_seen).toISOString();
        if (data.last_seen) data.last_seen = new Date(data.last_seen).toISOString();
        if (data.event_count) data.event_count = parseInt(data.event_count);
        const ok = await postData("/alerts", data, btnAlert);
        if (ok) { formAlert.reset(); loadAllData(); }
    });

    // ── Incident Form
    const formIncident = document.getElementById("form-incident");
    const btnIncident = formIncident.querySelector("button[type=submit]");
    btnIncident.setAttribute("data-label", btnIncident.textContent);
    formIncident.addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = formToJSON(formIncident);
        if (data.created_at) data.created_at = new Date(data.created_at).toISOString();
        if (data.risk_score) data.risk_score = parseInt(data.risk_score);
        const ok = await postData("/incidents", data, btnIncident);
        if (ok) { formIncident.reset(); loadAllData(); }
    });

    // ── User Form
    const formUser = document.getElementById("form-user");
    const btnUser = formUser.querySelector("button[type=submit]");
    btnUser.setAttribute("data-label", btnUser.textContent);
    formUser.addEventListener("submit", async (e) => {
        e.preventDefault();
        const data = formToJSON(formUser);
        if (data.risk_score) data.risk_score = parseInt(data.risk_score);
        const ok = await postData("/users", data, btnUser);
        if (ok) formUser.reset();
    });
}

// ─────────────────────────────────────────────────────────────────────────────
// Data Fetching
// ─────────────────────────────────────────────────────────────────────────────

async function loadAllData() {
    showLoading(true);
    await Promise.all([
        fetchMetrics(),
        fetchIncidents(),
        fetchAlerts(),
        fetchRecentEvents()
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

        document.getElementById("page-incidents").textContent = `Page ${incidentPage}`;
        document.getElementById("prev-incidents").disabled = incidentPage === 1;
        document.getElementById("next-incidents").disabled = data.data.length < LIMIT;
    } catch (err) {
        console.error("Error fetching incidents:", err);
        showToast("Failed to load incidents", "error");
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

        document.getElementById("page-alerts").textContent = `Page ${alertPage}`;
        document.getElementById("prev-alerts").disabled = alertPage === 1;
        document.getElementById("next-alerts").disabled = data.data.length < LIMIT;
    } catch (e) {
        console.error("Failed to fetch alerts", e);
    }
}

// ─────────────────────────────────────────────────────────────────────────────
// Rendering
// ─────────────────────────────────────────────────────────────────────────────

function renderDashboard(data) {
    document.getElementById("val-total-events").textContent = data.total_events || 0;
    document.getElementById("val-total-alerts").textContent = data.total_alerts || 0;
    document.getElementById("val-open-incidents").textContent = data.open_incidents || 0;

    // Render Bars
    const chartContainer = document.getElementById("alerts-rule-chart");
    chartContainer.innerHTML = "";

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

// ─────────────────────────────────────────────────────────────────────────────
// Auto-Fill & Context Selection
// ─────────────────────────────────────────────────────────────────────────────

async function fetchRecentEvents() {
    try {
        const res = await fetch(`${API_BASE}/events/recent`);
        const data = await res.json();
        recentEvents = data.data || [];
        populateContextDropdowns();
    } catch (err) {
        console.error("Error fetching recent events:", err);
    }
}

function populateContextDropdowns() {
    const selects = document.querySelectorAll('.context-select');
    selects.forEach(select => {
        const defaultOpt = select.options[0];
        select.innerHTML = '';
        select.appendChild(defaultOpt);

        recentEvents.forEach(evt => {
            const opt = document.createElement('option');
            opt.value = evt.event_id;
            opt.textContent = `[${evt.event_type}] ${evt.user} from ${evt.source_ip} - ${new Date(evt.timestamp).toLocaleString()}`;
            select.appendChild(opt);
        });
    });
}

function handleContextSelection(e) {
    const eventId = e.target.value;
    if (!eventId) return;

    const evt = recentEvents.find(x => x.event_id === eventId);
    if (!evt) return;

    const form = e.target.closest('form');

    // Auto populate common fields from Context Event into the current form
    if (form.elements['user']) form.elements['user'].value = evt.user;
    if (form.elements['source_ip']) form.elements['source_ip'].value = evt.source_ip;
    if (form.elements['destination_ip']) form.elements['destination_ip'].value = evt.destination_ip || '';
    if (form.elements['host']) form.elements['host'].value = evt.host || '';

    showToast(`Context applied from Event: ${evt.event_type}`, "success");
}

function setupAutoFillAndContext() {
    document.querySelectorAll('.context-select').forEach(select => {
        select.addEventListener('change', handleContextSelection);
    });

    document.querySelectorAll('.btn-randomize').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const target = btn.getAttribute('data-target');
            generateRandomData(target);

            const form = btn.closest('form');
            const contextSelect = form.querySelector('.context-select');
            if (contextSelect) contextSelect.value = '';
        });
    });

    const tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            const targetType = btn.getAttribute('data-tab').replace('tab-', '');
            const form = document.getElementById(`form-${targetType}`);
            if (form && !form.elements['user']?.value && !form.elements['username']?.value) {
                generateRandomData(targetType);
            }
        });
    });
}

function generateRandomData(type) {
    const form = document.getElementById(`form-${type}`);
    if (!form) return;

    const users = ["alice.smith", "bob.jones", "charlie.d", "david.kim", "eve.w", "admin", "service_account"];
    const ips = ["192.168.1.10", "10.0.0.5", "172.16.0.4", "8.8.8.8", "192.168.100.50"];
    const rules = ["Brute Force Detected", "Suspicious Lateral Movement", "Impossible Travel", "Data Exfiltration Attempt", "Multiple Failed Logins"];
    const statuses = ["success", "failure", "blocked"];
    const depts = ["engineering", "sales", "hr", "finance", "it"];

    const r = (arr) => arr[Math.floor(Math.random() * arr.length)];
    const rNum = (max) => Math.floor(Math.random() * max) + 1;

    // Reset before filling
    form.reset();

    // Now Date string for datetime-local
    const now = new Date();
    // adjust to local timezone for the input field
    now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
    const nowLocal = now.toISOString().slice(0, 16);

    if (type === 'event') {
        form.elements['user'].value = r(users);
        form.elements['source_ip'].value = r(ips);
        form.elements['destination_ip'].value = rNum(2) === 1 ? r(ips) : '';
        const typesSelect = form.elements['event_type'];
        typesSelect.selectedIndex = rNum(typesSelect.options.length - 1);
        form.elements['status'].value = r(statuses);
        form.elements['geo'].value = rNum(2) === 1 ? "US" : "EU";
        form.elements['host'].value = `workstation-${rNum(99)}`;
    }
    else if (type === 'alert') {
        form.elements['rule_name'].value = r(rules);
        const sevSelect = form.elements['severity'];
        sevSelect.selectedIndex = rNum(sevSelect.options.length - 1);
        form.elements['user'].value = r(users);
        form.elements['source_ip'].value = r(ips);
        form.elements['first_seen'].value = nowLocal;
        form.elements['event_count'].value = rNum(50);
    }
    else if (type === 'incident') {
        form.elements['status'].value = r(["open", "in_progress"]);
        form.elements['risk_score'].value = rNum(100);
        form.elements['description'].value = "Auto-generated incident summary for testing purposes.";
    }
    else if (type === 'user') {
        form.elements['username'].value = r(users) + rNum(999);
        form.elements['department'].value = r(depts);
        form.elements['risk_score'].value = rNum(100);
    }
}
