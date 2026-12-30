async function loadDashboard() {
  const summaryRes = await fetch("/api/summary");
  const summary = await summaryRes.json();

  document.getElementById("count").textContent = summary.transaction_count;
  document.getElementById("spend").textContent = formatCents(summary.total_spend_cents);
  document.getElementById("income").textContent = formatCents(summary.total_income_cents);
  document.getElementById("net").textContent = formatCents(summary.net_cents);

  renderMonthlyChart(summary.monthly);
  renderCategoryChart(summary.by_category);
  await loadForecast();
  await loadAnomalies();
  await loadTransactions();
}

async function loadForecast() {
  const res = await fetch("/api/forecast?horizon=3");
  const data = await res.json();

  const info = document.getElementById("forecast-info");
  const ev = data.evaluation || {};
  if (ev.chosen_model && ev.chosen_model !== "none") {
    info.textContent = `Model: ${ev.chosen_model} | Baseline MAE: ${formatCents(ev.baseline_mae_cents ?? 0)} | Model MAE: ${formatCents(ev.model_mae_cents ?? 0)}`;
  } else {
    info.textContent = "Not enough monthly data yet for evaluation.";
  }

  renderForecastChart(data.historical || [], data.forecast || []);
}

async function loadAnomalies() {
  const res = await fetch("/api/anomalies");
  const data = await res.json();

  const info = document.getElementById("anomalies-info");
  const list = document.getElementById("anomalies-list");
  list.innerHTML = "";

  if (!data.count) {
    info.textContent = "No anomalies detected.";
    return;
  }

  info.textContent = `${data.count} potential anomaly(ies) detected`;
  for (const item of data.anomalies) {
    const li = document.createElement("li");
    li.style.marginBottom = "6px";
    li.innerHTML = `
      <strong>${escapeHtml(item.type)}</strong> — ${item.date} — ${escapeHtml(item.description)}
      (${formatCents(item.amount_cents)}) <span style="color:#94a3b8">${escapeHtml(item.reason)}</span>
    `;
    list.appendChild(li);
  }
}

async function loadTransactions() {
  const res = await fetch("/api/transactions?limit=50");
  const rows = await res.json();
  const tbody = document.getElementById("tx-body");
  tbody.innerHTML = "";
  for (const tx of rows) {
    const tr = document.createElement("tr");
    const amountClass = tx.amount_cents < 0 ? "amount-neg" : "amount-pos";
    tr.innerHTML = `
      <td>${tx.date}</td>
      <td>${escapeHtml(tx.description)}</td>
      <td>${escapeHtml(tx.category)}</td>
      <td class="${amountClass}">${formatCents(tx.amount_cents)}</td>
    `;
    tbody.appendChild(tr);
  }
}

function formatCents(cents) {
  return "$" + (cents / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

let monthlyChart = null;
function renderMonthlyChart(monthly) {
  const ctx = document.getElementById("monthlyChart");
  if (monthlyChart) monthlyChart.destroy();
  monthlyChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels: monthly.map(m => m.month),
      datasets: [
        { label: "Spend", data: monthly.map(m => m.spend_cents / 100), backgroundColor: "#38bdf8" },
        { label: "Income", data: monthly.map(m => m.income_cents / 100), backgroundColor: "#4ade80" }
      ]
    },
    options: { responsive: true }
  });
}

let categoryChart = null;
function renderCategoryChart(byCategory) {
  const ctx = document.getElementById("categoryChart");
  if (categoryChart) categoryChart.destroy();
  categoryChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: byCategory.map(c => c.category),
      datasets: [{ data: byCategory.map(c => c.spend_cents / 100) }]
    },
    options: { responsive: true }
  });
}

let forecastChart = null;
function renderForecastChart(historical, forecast) {
  const ctx = document.getElementById("forecastChart");
  if (forecastChart) forecastChart.destroy();

  const histLabels = historical.map(m => m.month);
  const fcLabels = forecast.map(m => m.month);
  const labels = [...histLabels, ...fcLabels];

  const histData = [...historical.map(m => m.spend_cents / 100), ...fcLabels.map(() => null)];
  const fcData = [...histLabels.map(() => null), ...forecast.map(m => m.spend_cents / 100)];

  forecastChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "Historical spend", data: histData, borderColor: "#38bdf8", tension: 0.2 },
        { label: "Forecast", data: fcData, borderColor: "#fbbf24", borderDash: [6, 4], tension: 0.2 }
      ]
    },
    options: { responsive: true }
  });
}

document.getElementById("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fileInput = document.getElementById("csv-file");
  const status = document.getElementById("upload-status");
  if (!fileInput.files.length) {
    status.textContent = "Choose a CSV file first.";
    return;
  }
  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  status.textContent = "Uploading...";
  const res = await fetch("/api/transactions/import", { method: "POST", body: formData });
  const data = await res.json();
  status.textContent = `Imported ${data.imported}, duplicates ${data.duplicates}, invalid ${data.invalid}`;
  await loadDashboard();
});

loadDashboard();
