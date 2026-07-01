// Illustrative data only — not connected to any live CGTMSE system.
// Bucket labels follow standard RBI early-warning terminology (SMA-0/1/2),
// paired with plain-English "EMI missed" phrasing for non-technical readers.
const MLI_MOCK = {
  asOf: "30 Jun 2026",
  kpis: {
    activeMlis: 276,
    newBorrowersMtd: 4820,
    claimsLodgedMtd: 312,
    recoveryRatePct: 38.4,
  },
  ewsBuckets: {
    labels: ["SMA-0 (1st EMI missed)", "SMA-1 (2nd EMI missed)", "SMA-2 (3rd EMI missed)"],
    accounts: [18420, 6210, 2340],
  },
  months: ["Feb", "Mar", "Apr", "May", "Jun", "Jul"],
  claimsTrend: {
    count: [265, 281, 299, 270, 305, 312],
    amountCr: [42.1, 45.6, 49.8, 44.2, 48.9, 51.3],
  },
  onboardingTrend: [3900, 4100, 4350, 4200, 4600, 4820],
  recoveryTrend: {
    recoveredCr: [12.1, 13.4, 15.0, 14.2, 16.8, 17.9],
    recoveryRatePct: [33.0, 34.5, 36.0, 35.2, 37.8, 38.4],
  },
  mliLeaderboard: [
    { name: "MLI – Public Sector Bank A", activeAccounts: 48210, npaPct: 3.2, claimsLodged: 62, recoveryRatePct: 41.2 },
    { name: "MLI – Public Sector Bank B", activeAccounts: 39840, npaPct: 4.1, claimsLodged: 58, recoveryRatePct: 36.8 },
    { name: "MLI – Private Bank C", activeAccounts: 33110, npaPct: 2.6, claimsLodged: 34, recoveryRatePct: 44.5 },
    { name: "MLI – Private Bank D", activeAccounts: 28950, npaPct: 3.8, claimsLodged: 41, recoveryRatePct: 39.1 },
    { name: "MLI – Small Finance Bank E", activeAccounts: 21200, npaPct: 5.4, claimsLodged: 47, recoveryRatePct: 29.7 },
    { name: "MLI – NBFC F", activeAccounts: 18670, npaPct: 6.1, claimsLodged: 39, recoveryRatePct: 27.3 },
    { name: "MLI – NBFC G", activeAccounts: 14330, npaPct: 4.7, claimsLodged: 22, recoveryRatePct: 33.9 },
    { name: "MLI – Regional Rural Bank H", activeAccounts: 9870, npaPct: 5.9, claimsLodged: 9, recoveryRatePct: 25.4 },
  ],
};

let _mliCharts = [];

function _themeColors() {
  const dark = document.body.classList.contains("theme-dark");
  return {
    text: dark ? "#c9d6e3" : "#4a5a6a",
    grid: dark ? "rgba(255,255,255,0.08)" : "rgba(15,40,70,0.08)",
    blue: dark ? "#4fa8e0" : "#1f8fd4",
    blueDark: dark ? "#7cc4ef" : "#0c5f9e",
    orange: "#f47920",
    green: "#2fa86a",
  };
}

function renderDashboardCharts() {
  const canvasIds = ["chart-ews", "chart-claims", "chart-onboarding", "chart-recovery"];
  if (canvasIds.some((id) => !document.getElementById(id))) return;
  if (typeof Chart === "undefined") return;

  _mliCharts.forEach((c) => c.destroy());
  _mliCharts = [];

  const c = _themeColors();
  Chart.defaults.color = c.text;
  Chart.defaults.font.family = "inherit";

  const kpi = MLI_MOCK.kpis;
  const setText = (id, val) => {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
  };
  setText("kpi-mlis", kpi.activeMlis.toLocaleString("en-IN"));
  setText("kpi-onboarded", kpi.newBorrowersMtd.toLocaleString("en-IN"));
  setText("kpi-claims", kpi.claimsLodgedMtd.toLocaleString("en-IN"));
  setText("kpi-recovery", kpi.recoveryRatePct + "%");
  setText("dash-asof", MLI_MOCK.asOf);

  _mliCharts.push(new Chart(document.getElementById("chart-ews"), {
    type: "bar",
    data: {
      labels: MLI_MOCK.ewsBuckets.labels,
      datasets: [{
        label: "Accounts",
        data: MLI_MOCK.ewsBuckets.accounts,
        backgroundColor: [c.blue, c.orange, "#d64545"],
        borderRadius: 6,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        y: { grid: { color: c.grid }, beginAtZero: true },
        x: { grid: { display: false } },
      },
    },
  }));

  _mliCharts.push(new Chart(document.getElementById("chart-claims"), {
    type: "line",
    data: {
      labels: MLI_MOCK.months,
      datasets: [{
        label: "Claims lodged (count)",
        data: MLI_MOCK.claimsTrend.count,
        borderColor: c.blueDark,
        backgroundColor: c.blueDark,
        tension: 0.35,
        fill: false,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { grid: { color: c.grid }, beginAtZero: true }, x: { grid: { display: false } } },
    },
  }));

  _mliCharts.push(new Chart(document.getElementById("chart-onboarding"), {
    type: "bar",
    data: {
      labels: MLI_MOCK.months,
      datasets: [{
        label: "New borrowers onboarded",
        data: MLI_MOCK.onboardingTrend,
        backgroundColor: c.green,
        borderRadius: 6,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: { y: { grid: { color: c.grid }, beginAtZero: true }, x: { grid: { display: false } } },
    },
  }));

  _mliCharts.push(new Chart(document.getElementById("chart-recovery"), {
    type: "line",
    data: {
      labels: MLI_MOCK.months,
      datasets: [
        {
          label: "Recovery rate (%)",
          data: MLI_MOCK.recoveryTrend.recoveryRatePct,
          borderColor: c.orange,
          backgroundColor: c.orange,
          tension: 0.35,
          yAxisID: "y",
        },
        {
          label: "Amount recovered (₹ Cr)",
          data: MLI_MOCK.recoveryTrend.recoveredCr,
          borderColor: c.blue,
          backgroundColor: c.blue,
          tension: 0.35,
          yAxisID: "y1",
        },
      ],
    },
    options: {
      plugins: { legend: { position: "bottom" } },
      scales: {
        y: { position: "left", grid: { color: c.grid }, title: { display: true, text: "%" } },
        y1: { position: "right", grid: { display: false }, title: { display: true, text: "₹ Cr" } },
        x: { grid: { display: false } },
      },
    },
  }));

  const tbody = document.getElementById("mli-leaderboard-body");
  if (tbody) {
    tbody.innerHTML = MLI_MOCK.mliLeaderboard
      .map(
        (m) => `
        <tr>
          <td>${m.name}</td>
          <td>${m.activeAccounts.toLocaleString("en-IN")}</td>
          <td class="${m.npaPct > 5 ? "flag-high" : ""}">${m.npaPct.toFixed(1)}%</td>
          <td>${m.claimsLodged}</td>
          <td>${m.recoveryRatePct.toFixed(1)}%</td>
        </tr>`
      )
      .join("");
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const dashTab = document.querySelector('.tab[data-tab="dashboard"]');
  if (dashTab) dashTab.addEventListener("click", () => setTimeout(renderDashboardCharts, 30));
  if (document.getElementById("panel-dashboard")?.classList.contains("active")) {
    renderDashboardCharts();
  }
});
