const DASHBOARD_URL = "../outputs/backend/dashboard.json";
const API_PORT = (typeof window !== "undefined" && window.FYP_API_PORT) || 9517;
const API_BASE = `http://127.0.0.1:${API_PORT}`;

let dashboardData = null;
let visibleNodes = [];
let manualRequestSeq = 0;

document.addEventListener("DOMContentLoaded", () => initializeDashboard());

async function initializeDashboard() {
    setStatus("Loading temporal-network dashboard artifacts...");
    try {
        const response = await fetch(DASHBOARD_URL, { cache: "no-store" });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        dashboardData = await response.json();
        visibleNodes = dashboardData.top_nodes || [];
        renderMeta();
        renderOverview();
        renderDensityChart();
        renderStructureChart();
        renderFlowChart();
        renderTrajectoryChart();
        renderMixingChart();
        renderWeeklyChart();
        buildManualForm();
        bindFilters();
        renderNodeTable(visibleNodes);
        runManualQuery();
        setStatus("Dashboard loaded from generated backend artifacts.");
    } catch (error) {
        console.error(error);
        setStatus("Backend output is missing. Run ./run/run_backend.ps1 and refresh this page.");
    }
}

function renderMeta() {
    document.getElementById("generatedAt").textContent = `Generated: ${dashboardData.project.generated_at}`;
}

function renderOverview() {
    const overview = dashboardData.overview;
    document.getElementById("activeNodes").textContent = overview.active_nodes;
    document.getElementById("peakDay").textContent = overview.peak_day;
    document.getElementById("peakDensity").textContent = Number(overview.peak_density).toFixed(4);
    document.getElementById("avgReciprocity").textContent = Number(overview.avg_reciprocity).toFixed(4);
}

function renderDensityChart() {
    const rows = dashboardData.daily_metrics || [];
    Plotly.newPlot("densityChart", [{ type: "scatter", mode: "lines", x: rows.map((row) => row.day), y: rows.map((row) => row.density), line: { color: "#0f5b78", width: 3 } }], buildLineLayout("Density"), quietPlotConfig());
}

function renderStructureChart() {
    const rows = dashboardData.daily_metrics || [];
    Plotly.newPlot("structureChart", [
        { type: "scatter", mode: "lines", name: "Reciprocity", x: rows.map((row) => row.day), y: rows.map((row) => row.reciprocity), line: { color: "#d26d3d", width: 3 } },
        { type: "scatter", mode: "lines", name: "Degree centralization", x: rows.map((row) => row.day), y: rows.map((row) => row.degree_centralization), line: { color: "#0f5b78", width: 3 } },
    ], buildLineLayout("Score"), quietPlotConfig());
}

function renderFlowChart() {
    const rows = dashboardData.daily_metrics || [];
    Plotly.newPlot("flowChart", [
        { type: "bar", name: "Formation", x: rows.map((row) => row.day), y: rows.map((row) => row.formation), marker: { color: "#0f5b78" } },
        { type: "bar", name: "Dissolution", x: rows.map((row) => row.day), y: rows.map((row) => row.dissolution), marker: { color: "#d26d3d" } },
    ], { ...buildLineLayout("Edge spells"), barmode: "group" }, quietPlotConfig());
}

function renderTrajectoryChart() {
    const rows = dashboardData.top_trajectories || [];
    const grouped = groupBy(rows, "node_id");
    const traces = Object.entries(grouped).map(([nodeId, nodeRows]) => ({
        type: "scatter",
        mode: "lines",
        name: `Node ${nodeId}`,
        x: nodeRows.map((row) => row.day),
        y: nodeRows.map((row) => row.degree),
    }));
    Plotly.newPlot("trajectoryChart", traces, buildLineLayout("Degree"), quietPlotConfig());
}

function renderMixingChart() {
    const rows = dashboardData.mixing_series || [];
    const grouped = groupBy(rows, "mixing");
    const traces = Object.entries(grouped).map(([label, mixRows]) => ({
        type: "scatter",
        mode: "lines",
        name: label,
        x: mixRows.map((row) => row.day),
        y: mixRows.map((row) => row.frequency),
    }));
    Plotly.newPlot("mixingChart", traces, buildLineLayout("Frequency"), quietPlotConfig());
}

function renderWeeklyChart() {
    const rows = dashboardData.weekly_summary || [];
    Plotly.newPlot("weeklyChart", [{ type: "bar", x: rows.map((row) => row.week_label), y: rows.map((row) => row.max_active_edges), marker: { color: "#0f5b78" } }], buildLineLayout("Max active edges", 80), quietPlotConfig());
}

function buildManualForm() {
    const form = document.getElementById("manualForm");
    form.innerHTML = "";
    const fields = [
        { name: "startDay", label: "Start day", defaultValue: dashboardData.manual_demo.default_start_day },
        { name: "endDay", label: "End day", defaultValue: dashboardData.manual_demo.default_end_day },
        { name: "focalNode", label: "Focal node id", defaultValue: dashboardData.manual_demo.default_focal_node },
        { name: "minDegree", label: "Minimum degree", defaultValue: dashboardData.manual_demo.default_min_degree },
    ];
    for (const field of fields) {
        const wrapper = document.createElement("div");
        wrapper.className = "input-field";
        wrapper.innerHTML = `<label for="field-${field.name}">${field.label}</label>`;
        const input = document.createElement("input");
        input.type = "number";
        input.id = `field-${field.name}`;
        input.value = field.defaultValue;
        wrapper.appendChild(input);
        form.appendChild(wrapper);
    }
    const actions = document.createElement("div");
    actions.className = "form-actions";
    const submitButton = document.createElement("button");
    submitButton.type = "submit";
    submitButton.textContent = "Analyze Window";
    const resetButton = document.createElement("button");
    resetButton.type = "button";
    resetButton.className = "secondary";
    resetButton.textContent = "Reset Defaults";
    resetButton.addEventListener("click", () => {
        fields.forEach((field) => { document.getElementById(`field-${field.name}`).value = field.defaultValue; });
        runManualQuery();
    });
    actions.appendChild(submitButton);
    actions.appendChild(resetButton);
    form.appendChild(actions);
    form.addEventListener("submit", (event) => { event.preventDefault(); runManualQuery(); });
}

async function runManualQuery() {
    const summary = document.getElementById("manualSummary");
    const values = {
        startDay: Number(document.getElementById("field-startDay").value || 1),
        endDay: Number(document.getElementById("field-endDay").value || 1),
        focalNode: Number(document.getElementById("field-focalNode").value || 0),
        minDegree: Number(document.getElementById("field-minDegree").value || 0),
    };
    const requestId = ++manualRequestSeq;
    summary.innerHTML = "<em>Contacting backend API...</em>";
    let payload;
    try {
        const response = await fetch(`${API_BASE}/predict`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ values })
        });
        payload = await response.json();
        if (!response.ok) {
            summary.innerHTML = `<strong>Backend error (HTTP ${response.status}).</strong><br><small>${payload.detail || payload.error || ""}</small>`;
            return;
        }
    } catch (error) {
        if (requestId !== manualRequestSeq) return;
        summary.innerHTML = `<strong>Backend unreachable.</strong> Start <code>run/run_backend.ps1</code> (port ${API_PORT}).<br><small>${error.message}</small>`;
        return;
    }
    if (requestId !== manualRequestSeq) return;

    const p = payload.prediction || {};
    const topMixing = payload.top_mixing || [];
    summary.innerHTML = `<strong>Window ${p.window?.start_day}-${p.window?.end_day}</strong>Overlapping edge spells: ${p.overlapping_edges}<br>Nodes meeting degree threshold ${values.minDegree}: ${p.qualifying_nodes}<br>Forward-reachable nodes from ${p.focal_node}: ${p.reachable_from_focal}<br><small>Served by FastAPI on :${API_PORT}</small>`;

    Plotly.newPlot("manualChart", [{ type: "bar", x: topMixing.map((item) => item.pattern), y: topMixing.map((item) => item.count), marker: { color: "#0f5b78" } }], buildLineLayout("Frequency", 90), quietPlotConfig());
}

function bindFilters() {
    document.getElementById("nodeSearch").addEventListener("input", () => {
        const query = document.getElementById("nodeSearch").value.trim().toLowerCase();
        visibleNodes = (dashboardData.top_nodes || []).filter((node) => String(node.role1).toLowerCase().includes(query) || String(node.country).toLowerCase().includes(query) || String(node.expert_level).toLowerCase().includes(query));
        renderNodeTable(visibleNodes);
    });
}

function renderNodeTable(nodes) {
    const body = document.getElementById("nodeTableBody");
    body.innerHTML = "";
    for (const node of nodes.slice(0, 120)) {
        const row = document.createElement("tr");
        row.innerHTML = `<td>${node.node_id}</td><td><span class="pill">${node.expert_level}</span></td><td>${node.role1}</td><td>${node.country}</td><td>${node.Degree}</td><td>${node.InDegree}</td><td>${node.OutDegree}</td><td>${Number(node.Pagerank).toFixed(4)}</td>`;
        body.appendChild(row);
    }
}

function buildLineLayout(yTitle, bottom = 60) {
    return {
        margin: { t: 20, r: 20, b: bottom, l: 50 },
        paper_bgcolor: "rgba(0,0,0,0)",
        plot_bgcolor: "rgba(0,0,0,0)",
        xaxis: { title: "Day", gridcolor: "#dce5e5" },
        yaxis: { title: yTitle, gridcolor: "#dce5e5" },
    };
}

function quietPlotConfig() { return { responsive: true, displayModeBar: false }; }

function groupBy(rows, key) {
    return rows.reduce((groups, row) => {
        const value = row[key];
        groups[value] = groups[value] || [];
        groups[value].push(row);
        return groups;
    }, {});
}

function setStatus(message) { document.getElementById("statusMessage").textContent = message; }