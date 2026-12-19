async function loadDashboard() {
  const summaryRes = await fetch("/api/summary");
  const summary = await summaryRes.json();

  document.getElementById("count").textContent = summary.transaction_count;
  document.getElementById("spend").textContent = formatCents(summary.total_spend_cents);
  document.getElementById("income").textContent = formatCents(summary.total_income_cents);
  document.getElementById("net").textContent = formatCents(summary.net_cents);

  renderMonthlyChart(summary.monthly);
  renderCategoryChart(summary.by_category);
  await loadTransactions();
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
