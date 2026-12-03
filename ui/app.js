const state = { features: [], reports: [], packages: [], statusFilter: "all", selectedFeature: null, activeJob: null, poller: null };
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[character]));
}

function notify(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  window.setTimeout(() => toast.classList.remove("show"), 4200);
}

function navigate(page) {
  $$(".page").forEach(section => section.classList.toggle("active", section.id === `page-${page}`));
  $$(".nav-link").forEach(link => link.classList.toggle("active", link.dataset.page === page));
  $("#page-title").textContent = ({
    overview: "Overview", features: "Feature catalog", run: "Build tasks",
    validate: "Validate packages", history: "Run history"
  })[page] || "Overview";
  if (page === "features") renderFeatures();
  if (page === "run") updateBuildSummary();
  if (page === "validate") renderPackages();
  if (page === "history") renderHistory();
}

function statusLabel(status) {
  return `<span class="status-pill ${["ready", "candidate", "discovered"].includes(status) ? status : "other"}">${escapeHtml(status || "unknown")}</span>`;
}

function renderMetrics() {
  const ready = state.features.filter(feature => feature.status === "ready").length;
  const categories = new Set(state.features.map(feature => feature.feature_type).filter(Boolean)).size;
  const successes = state.reports.reduce((count, report) =>
    count + (report.tasks || []).filter(task => task.passed).length, 0);
  $("#metric-features").textContent = state.features.length;
  $("#metric-ready").textContent = ready;
  $("#metric-packages").textContent = state.packages.length;
  $("#metric-passes").textContent = successes;
  $("#rubric-variation").textContent = `${state.features.length} blueprints across ${categories} task categories`;
  $("#rubric-ready").textContent = `${ready} ready blueprints`;
  $("#nav-feature-count").textContent = state.features.length;
  $("#updated-label").textContent = `Refreshed ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
  $("#count-all").textContent = state.features.length;
  $("#count-ready").textContent = ready;
  $("#count-candidate").textContent = state.features.filter(feature => feature.status === "candidate").length;
}

function renderRecent() {
  const reports = state.reports.slice(0, 4);
  $("#recent-reports").innerHTML = reports.length ? reports.map(report => {
    const tasks = report.tasks || [];
    const passed = tasks.filter(task => task.passed).length;
    return `<div class="recent-row"><span class="result-dot ${report.passed ? "" : "fail"}"></span><span class="recent-title">${escapeHtml(report.path)}</span><span class="recent-meta">${passed}/${tasks.length} PASS</span></div>`;
  }).join("") : `<div class="empty-state compact"><strong>No validation reports yet</strong><span>Generate and validate a task to see its results here.</span></div>`;
}

function renderFeatures() {
  const query = $("#feature-search").value.trim().toLowerCase();
  const filtered = state.features.filter(feature => {
    const matchesStatus = state.statusFilter === "all" || feature.status === state.statusFilter;
    const searchable = [feature.id, feature.title, feature.description, feature.feature_type,
      ...(feature.targets || []).map(target => `${target.path} ${target.symbol}`),
      ...(feature.success_criteria || [])].join(" ").toLowerCase();
    return matchesStatus && searchable.includes(query);
  });
  $("#feature-list").innerHTML = filtered.length ? filtered.map(feature => `
    <article class="feature-card ${state.selectedFeature === feature.id ? "selected" : ""}" data-feature="${escapeHtml(feature.id)}">
      <div class="feature-card-top"><h3>${escapeHtml(feature.title)}</h3>${statusLabel(feature.status)}</div>
      <p>${escapeHtml(feature.description)}</p>
      <div class="feature-card-meta"><span class="meta-tag">${escapeHtml(feature.id)}</span><span class="meta-tag">${escapeHtml(feature.feature_type)}</span><span class="meta-tag">${escapeHtml(feature.estimated_time || "")}</span></div>
    </article>`).join("") : `<div class="catalog-empty">No feature specifications match this filter.</div>`;
  $$(".feature-card").forEach(card => card.addEventListener("click", () => selectFeature(card.dataset.feature)));
  if (!state.selectedFeature && filtered.length) selectFeature(filtered[0].id);
  else if (state.selectedFeature && !filtered.some(feature => feature.id === state.selectedFeature)) {
    $("#feature-detail").innerHTML = `<div class="empty-state"><strong>No feature selected</strong><span>Choose a feature from the current filter.</span></div>`;
  }
}

function selectFeature(id) {
  const feature = state.features.find(item => item.id === id);
  if (!feature) return;
  state.selectedFeature = id;
  $$(".feature-card").forEach(card => card.classList.toggle("selected", card.dataset.feature === id));
  const targets = (feature.targets || []).map(target => `<div class="target-row">${escapeHtml(target.path)} <span>· ${escapeHtml(target.symbol)}</span></div>`).join("");
  const criteria = (feature.success_criteria || []).map(item => `<li>${escapeHtml(item)}</li>`).join("");
  const regressions = (feature.regression_tests || []).map(item => `<li>${escapeHtml(item)}</li>`).join("");
  const ready = feature.status === "ready";
  $("#feature-detail").innerHTML = `
    <div class="feature-card-meta">${statusLabel(feature.status)}<span class="meta-tag">${escapeHtml(feature.id)}</span><span class="meta-tag">${escapeHtml(feature.difficulty || "")}</span></div>
    <h2 class="detail-title">${escapeHtml(feature.title)}</h2>
    <p class="detail-description">${escapeHtml(feature.description)}</p>
    <div class="detail-section"><h4>SOURCE SCOPE</h4>${targets || `<span class="meta-tag">No source targets recorded</span>`}</div>
    <div class="detail-section"><h4>SUCCESS CRITERIA</h4><ul class="detail-list">${criteria || "<li>Criteria are not provided for this blueprint.</li>"}</ul></div>
    ${feature.rationale ? `<div class="detail-section"><h4>RATIONALE</h4><p class="detail-description">${escapeHtml(feature.rationale)}</p></div>` : ""}
    ${regressions ? `<div class="detail-section"><h4>REGRESSION COVERAGE</h4><ul class="detail-list">${regressions}</ul></div>` : ""}
    ${feature.reference_implementation ? `<div class="detail-section"><h4>IMPLEMENTATION DIRECTION</h4><p class="detail-description">${escapeHtml(feature.reference_implementation)}</p></div>` : ""}
    ${ready ? `<button class="button button-primary detail-action" data-build-feature="${escapeHtml(feature.id)}">Add to a build <span>→</span></button>` : `<div class="detail-section"><span class="meta-tag">This item is visible for planning; only ready items can be generated.</span></div>`}`;
  const buildButton = $("[data-build-feature]");
  if (buildButton) buildButton.addEventListener("click", () => {
    navigate("run");
    const checkbox = $(`#run-feature-list input[value="${CSS.escape(id)}"]`);
    if (checkbox) checkbox.checked = true;
    updateBuildSummary();
  });
}

function renderRunFeatures() {
  const ready = state.features.filter(feature => feature.status === "ready");
  $("#run-feature-list").innerHTML = ready.map(feature => `
    <label class="feature-select"><input type="checkbox" value="${escapeHtml(feature.id)}"><span>${escapeHtml(feature.id)}</span>${escapeHtml(feature.title)}</label>
  `).join("");
  $$("#run-feature-list input").forEach(input => input.addEventListener("change", updateBuildSummary));
}

function currentMode() {
  return $('input[name="mode"]:checked').value;
}

function defaultOutput(mode) {
  return ({curated: "output/ui-runs", all: "output/ui-runs", discover: "output/ui-discovery",
    submission: "output/ui-submission", analysis: "output/ui-analysis", replay: "demo/ui-replay"})[mode];
}

function updateBuildSummary() {
  const mode = currentMode();
  const labels = {curated: "Curated", all: "All ready", discover: "Discover", submission: "Submission", analysis: "Analysis", replay: "Demo replay"};
  const selected = $$("#run-feature-list input:checked").length;
  $("#feature-select-row").classList.toggle("hidden", mode !== "curated");
  $("#discovery-limit-row").classList.toggle("hidden", mode !== "discover");
  $("#summary-mode").textContent = labels[mode];
  $("#summary-selected").textContent = mode === "curated" ? `${selected} feature${selected === 1 ? "" : "s"}` : mode === "all" ? "All ready" : mode === "discover" ? "Auto-discovered" : mode === "submission" ? "Five tasks" : mode === "replay" ? "Demo + trials" : "Source scan";
  $("#summary-output").textContent = $("#output-folder").value || defaultOutput(mode);
  $("#build-summary-text").textContent = mode === "curated" ? "Choose the ready feature blueprints to include." : ({
    all: "Generate every ready task blueprint in the catalog.",
    discover: "Scan the selected Click checkout for eligible example commands.",
    submission: "Create the five-task submission package from supported examples.",
    analysis: "Inspect source symbols and write an analysis report without generating packages.",
    replay: "Generate a curated task and discovered examples, then run local Harbor Oracle/Nop trials."
  })[mode];
  const output = $("#output-folder");
  if (!output.dataset.userEdited) output.value = defaultOutput(mode);
  $("#summary-output").textContent = output.value;
}

function renderPackages() {
  const items = state.packages;
  $("#package-list").innerHTML = items.length ? items.map((item, index) => `
    <label class="package-item"><input type="checkbox" value="${escapeHtml(item.path)}"><span><strong>${escapeHtml(item.name)}</strong><small>${escapeHtml(item.path)}</small></span><span class="package-mark">▣</span></label>
  `).join("") : `<div class="no-packages">No generated packages found. Build tasks first, or place packages under output, demo, or submission.</div>`;
  $("#select-all-packages").textContent = "Select all";
}

function renderHistory() {
  const reports = state.reports;
  const taskCount = reports.reduce((sum, report) => sum + (report.tasks || []).length, 0);
  const passedCount = reports.reduce((sum, report) => sum + (report.tasks || []).filter(task => task.passed).length, 0);
  $("#history-stats").innerHTML = `
    <div class="history-stat"><strong>${reports.length}</strong><span>SAVED REPORTS</span></div>
    <div class="history-stat"><strong>${taskCount}</strong><span>TASK RESULTS</span></div>
    <div class="history-stat"><strong>${passedCount}</strong><span>PASSING TASKS</span></div>`;
  $("#history-list").innerHTML = reports.length ? reports.map((report, index) => {
    const tasks = report.tasks || [];
    const passed = tasks.filter(task => task.passed).length;
    const checks = tasks.flatMap(task => Object.entries(task.checks || {}).map(([name, check]) => ({task: task.task, name, ...check})));
    return `<article class="report-card" data-report="${index}">
      <div class="report-summary"><span class="result-dot ${report.passed ? "" : "fail"}"></span><div class="report-main"><strong>${escapeHtml(report.path)}</strong><small>${tasks.length} task${tasks.length === 1 ? "" : "s"} · ${passed} passing</small></div><span class="report-status ${report.passed ? "pass" : "fail"}">${report.error ? "REPORT ERROR" : report.passed ? "PASS" : "CHECK"}</span><span class="report-chevron">⌄</span></div>
      <div class="report-details">${tasks.length ? tasks.map(task => {
        const detail = task.agent
          ? `${task.agent}: reward ${task.reward ?? "none"} (expected ${task.expectedReward ?? "unknown"})`
          : task.mutation || "";
        return `<div class="report-task">${escapeHtml(task.task)} · ${task.passed ? "PASS" : "FAIL"}${detail ? ` · ${escapeHtml(detail)}` : ""}${task.error ? ` · ${escapeHtml(task.error)}` : ""}</div>`;
      }).join("") : `<div class="report-task">${escapeHtml(report.error || "No task results in this report.")}</div>`}
      ${checks.length ? `<div class="check-grid">${checks.map(check => `<div class="check-cell"><strong>${escapeHtml(check.name.replaceAll("_", " "))}</strong><span class="${check.expectedOutcomeObserved ? "pass-text" : "fail-text"}">${check.expectedOutcomeObserved ? "Expected outcome confirmed" : "Check failed"} · ${check.passed} pass / ${check.failed} fail</span></div>`).join("")}</div>` : ""}</div>
    </article>`;
  }).join("") : `<div class="panel empty-state"><span class="empty-symbol">◷</span><strong>No saved reports yet</strong><span>Validation, Harbor, and mutation reports under output, demo, and submission will appear here.</span></div>`;
  $$(".report-card").forEach(card => $(".report-summary", card).addEventListener("click", () => card.classList.toggle("open")));
}

async function loadState() {
  try {
    const response = await fetch("/api/state");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not load workspace data.");
    Object.assign(state, data);
    renderMetrics();
    renderRecent();
    renderRunFeatures();
    if ($("#page-features").classList.contains("active")) renderFeatures();
    if ($("#page-validate").classList.contains("active")) renderPackages();
    if ($("#page-history").classList.contains("active")) renderHistory();
  } catch (error) {
    notify(error.message);
  }
}

function showJob(job) {
  state.activeJob = job.id;
  $("#job-drawer").classList.remove("hidden");
  $("#job-title").textContent = job.label;
  $("#job-subtitle").textContent = job.status === "completed" ? `Finished successfully · ${job.outputPath}`
    : job.status === "failed" ? `Failed with exit code ${job.exitCode} · ${job.outputPath}`
      : `${job.status === "queued" ? "Queued" : "Running"} · ${job.outputPath}`;
  $("#job-indicator").className = `job-indicator ${job.status === "completed" ? "done" : job.status === "failed" ? "failed" : ""}`;
  $("#job-indicator").textContent = job.status === "completed" ? "✓" : job.status === "failed" ? "!" : "◌";
  $("#job-log").textContent = (job.logs || []).join("\n") || "Waiting for process output…";
  $("#job-log").scrollTop = $("#job-log").scrollHeight;
  $("#job-progress-bar").classList.toggle("finished", job.status === "completed" || job.status === "failed");
  if (job.status === "completed" || job.status === "failed") {
    if (state.poller) window.clearInterval(state.poller);
    state.poller = null;
    loadState();
    if (job.status === "failed") notify(`Process failed (exit ${job.exitCode}). Review the run log for details.`);
  }
}

function watchJob(jobId) {
  if (state.poller) window.clearInterval(state.poller);
  const poll = async () => {
    try {
      const response = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`);
      const job = await response.json();
      if (!response.ok) throw new Error(job.error || "Could not load job status.");
      showJob(job);
    } catch (error) {
      notify(error.message);
    }
  };
  poll();
  state.poller = window.setInterval(poll, 1200);
}

async function startJob(endpoint, payload) {
  try {
    const response = await fetch(endpoint, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not start the workflow.");
    showJob(result);
    watchJob(result.id);
  } catch (error) {
    notify(error.message);
  }
}

$$(".nav-link").forEach(button => button.addEventListener("click", () => navigate(button.dataset.page)));
$$("[data-goto]").forEach(button => button.addEventListener("click", () => navigate(button.dataset.goto)));
$("#refresh-button").addEventListener("click", loadState);
$("#history-refresh").addEventListener("click", loadState);
$("#feature-search").addEventListener("input", renderFeatures);
$$(".filter-pill").forEach(button => button.addEventListener("click", () => {
  state.statusFilter = button.dataset.status;
  $$(".filter-pill").forEach(pill => pill.classList.toggle("selected", pill === button));
  renderFeatures();
}));
$$('input[name="mode"]').forEach(radio => radio.addEventListener("change", () => {
  $$(".mode-card").forEach(card => card.classList.toggle("selected", $("input", card).checked));
  $("#output-folder").dataset.userEdited = "";
  updateBuildSummary();
}));
$("#output-folder").addEventListener("input", event => {
  event.target.dataset.userEdited = "true";
  $("#summary-output").textContent = event.target.value;
});
$("#select-all-packages").addEventListener("click", () => {
  const checks = $$("#package-list input[type=checkbox]");
  const allChecked = checks.length && checks.every(input => input.checked);
  checks.forEach(input => { input.checked = !allChecked; });
  $("#select-all-packages").textContent = allChecked ? "Select all" : "Clear selection";
});
$("#start-build").addEventListener("click", () => {
  const mode = currentMode();
  const payload = {
    mode,
    features: $$("#run-feature-list input:checked").map(input => input.value),
    discoveryLimit: Number($("#discovery-limit").value),
    commit: $("#commit").value,
    repoSource: $("#repo-source").value,
    output: $("#output-folder").value || defaultOutput(mode),
    author: $("#author").value,
    namespace: $("#namespace").value,
    zip: $("#zip-output").checked,
    upstream: $("#upstream-tests").checked
  };
  if (mode === "replay") {
    startJob("/api/replay", {commit: payload.commit, repoSource: payload.repoSource, output: payload.output});
  } else {
    startJob("/api/generate", payload);
  }
});
$("#start-validation").addEventListener("click", () => {
  const tasks = $$("#package-list input:checked").map(input => input.value);
  startJob("/api/validate", {
    tasks,
    repoSource: $("#validate-repo-source").value,
    report: $("#report-path").value,
    upstream: $("#validate-upstream").checked
  });
});
$("#start-harbor").addEventListener("click", () => {
  const tasks = $$("#package-list input:checked").map(input => input.value);
  startJob("/api/harbor", {
    tasks,
    repoSource: $("#validate-repo-source").value,
    output: $("#harbor-output").value
  });
});
$("#start-mutations").addEventListener("click", () => {
  startJob("/api/mutations", {
    tasks: $("#mutation-tasks").value,
    repoSource: $("#validate-repo-source").value,
    report: $("#mutation-report").value
  });
});
$("#job-minimize").addEventListener("click", () => $("#job-log").classList.toggle("hidden"));

loadState();
