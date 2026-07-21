const form = document.querySelector("#incident-form");
const analysisPane = document.querySelector("#analysis-pane");
const analyzeButton = document.querySelector("#analyze-button");
const historyBody = document.querySelector("#history-body");

const sample = {
  title: "Checkout API returning 503",
  logs: `2026-07-21T09:15:21Z service=checkout level=ERROR status=503 msg="db acquire timeout" pool_wait_ms=2800
2026-07-21T09:15:22Z service=checkout level=WARN msg="connection pool exhausted" active=20 idle=0 waiting=41
2026-07-21T09:15:23Z trace_id=7ad91 user_email=customer@example.com Authorization="Bearer demo-token-123456789"
2026-07-21T09:15:25Z service=postgres active_connections=98 max_connections=100`,
  question: "What should the on-call engineer check first?",
};

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatDate(value) {
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function setBusy(isBusy) {
  analyzeButton.disabled = isBusy;
  analyzeButton.textContent = isBusy ? "Analyzing…" : "Analyze incident";
}

function renderError(message) {
  analysisPane.innerHTML = `<div class="error-message" role="alert">${escapeHtml(message)}</div>`;
}

function renderAnalysis(analysis) {
  const causes = analysis.likely_causes
    .map((cause) => `<li>${escapeHtml(cause)}</li>`)
    .join("");
  const actions = analysis.next_actions
    .map((action) => `<li>${escapeHtml(action)}</li>`)
    .join("");
  const citations = analysis.citations
    .map(
      (citation) => `
        <li>
          <div class="citation-title">
            <strong>${escapeHtml(citation.title)}</strong>
            <code>${escapeHtml(citation.source)} · ${citation.score.toFixed(3)}</code>
          </div>
          <p>${escapeHtml(citation.excerpt)}</p>
        </li>`,
    )
    .join("");
  const trace = analysis.trace
    .map(
      (step) => `
        <tr>
          <td>${escapeHtml(step.name)}</td>
          <td>${escapeHtml(step.status)}</td>
          <td>${step.latency_ms} ms</td>
          <td>${escapeHtml(step.detail)}</td>
        </tr>`,
    )
    .join("");

  analysisPane.innerHTML = `
    <div class="analysis-header">
      <div>
        <h2 id="analysis-title">${escapeHtml(analysis.title)}</h2>
        <p class="analysis-meta">${escapeHtml(analysis.provider)} · ${Math.round(analysis.confidence * 100)}% confidence · ${escapeHtml(formatDate(analysis.created_at))}</p>
      </div>
      <div class="severity severity-${analysis.severity.toLowerCase()}" aria-label="Severity ${escapeHtml(analysis.severity)}">${escapeHtml(analysis.severity)}</div>
    </div>

    <p class="summary">${escapeHtml(analysis.summary)}</p>

    <div class="analysis-grid">
      <section class="analysis-section">
        <h3>Likely causes</h3>
        <ul>${causes}</ul>
      </section>
      <section class="analysis-section">
        <h3>Recommended checks</h3>
        <ol>${actions}</ol>
        <p class="approval-note">Human approval required before any operational change.</p>
      </section>
    </div>

    <section class="analysis-section">
      <h3>Runbook evidence</h3>
      <ol class="citation-list">${citations}</ol>
    </section>

    <section class="analysis-section">
      <h3>Execution trace</h3>
      <div class="table-scroll">
        <table class="trace-table">
          <thead><tr><th>Stage</th><th>Status</th><th>Latency</th><th>Evidence</th></tr></thead>
          <tbody>${trace}</tbody>
        </table>
      </div>
    </section>

    <details>
      <summary>View redacted logs</summary>
      <pre>${escapeHtml(analysis.redacted_logs)}</pre>
    </details>`;
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) {
    const detail = Array.isArray(body.detail)
      ? body.detail.map((item) => item.msg).join(", ")
      : body.detail;
    throw new Error(detail || `Request failed with status ${response.status}`);
  }
  return body;
}

async function loadHealth() {
  const state = document.querySelector("#provider-state");
  try {
    const health = await requestJson("/api/health");
    state.textContent = `${health.provider} provider · ${health.runbooks} runbooks`;
  } catch {
    state.textContent = "Service unavailable";
  }
}

async function loadHistory() {
  try {
    const incidents = await requestJson("/api/incidents?limit=10");
    if (!incidents.length) {
      historyBody.innerHTML = '<tr><td colspan="5" class="table-message">No analyses yet.</td></tr>';
      return;
    }
    historyBody.innerHTML = incidents
      .map(
        (incident) => `
          <tr>
            <td>${escapeHtml(incident.title)}</td>
            <td>${escapeHtml(incident.severity)}</td>
            <td>${escapeHtml(incident.provider)}</td>
            <td>${escapeHtml(formatDate(incident.created_at))}</td>
            <td><button class="row-button" type="button" data-incident-id="${escapeHtml(incident.id)}">Open</button></td>
          </tr>`,
      )
      .join("");
  } catch (error) {
    historyBody.innerHTML = `<tr><td colspan="5" class="table-message">${escapeHtml(error.message)}</td></tr>`;
  }
}

document.querySelector("#load-sample").addEventListener("click", () => {
  document.querySelector("#incident-title").value = sample.title;
  document.querySelector("#incident-logs").value = sample.logs;
  document.querySelector("#incident-question").value = sample.question;
  document.querySelector("#incident-title").focus();
});

document.querySelector("#refresh-history").addEventListener("click", loadHistory);

historyBody.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-incident-id]");
  if (!button) return;
  try {
    renderAnalysis(await requestJson(`/api/incidents/${button.dataset.incidentId}`));
    analysisPane.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    renderError(error.message);
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  setBusy(true);
  const data = new FormData(form);
  try {
    const analysis = await requestJson("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: data.get("title"),
        logs: data.get("logs"),
        question: data.get("question"),
      }),
    });
    renderAnalysis(analysis);
    await loadHistory();
  } catch (error) {
    renderError(error.message);
  } finally {
    setBusy(false);
  }
});

loadHealth();
loadHistory();
