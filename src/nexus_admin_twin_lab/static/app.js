const byId = (id) => document.getElementById(id);
const statusBox = byId('status-message');
let state = null;

function setStatus(message, kind = 'busy') {
  statusBox.textContent = message;
  statusBox.className = kind;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || body.errorSummary || `${response.status} ${response.statusText}`);
  return body;
}

function badge(value) { return `<span class="badge ${String(value).replaceAll(' ', '_')}">${value}</span>`; }
function fmt(value) { return value === null || value === undefined ? '—' : new Intl.NumberFormat('ja-JP', { maximumFractionDigits: 6 }).format(value); }

function syncScenarioSelection() {
  const select = byId('scenario-select');
  const currentName = state?.scenario?.name;
  if (currentName && Array.from(select.options).some(option => option.value === currentName)) {
    select.value = currentName;
  }
}

function render() {
  byId('environment').textContent = 'isolated / synthetic';
  byId('current-scenario').textContent = state.scenario?.name || '—';
  byId('identity-count').textContent = fmt(state.counts.identities);
  byId('ticket-count').textContent = fmt(state.tickets.filter(t => t.status !== 'resolved').length);
  byId('fault-count').textContent = fmt(state.counts.active_faults);

  syncScenarioSelection();
  const latestRun = state.runs.find(run => run.workflow === 'license-capacity-sentinel');
  const effectiveResult = latestRun?.result?.effective_result || latestRun?.result;
  const latestResult = Array.isArray(effectiveResult?.systems) ? effectiveResult.systems : [];
  const resultBySystem = Object.fromEntries(latestResult.map(x => [x.system_id, x]));
  byId('license-body').innerHTML = state.licenses.map(row => {
    const result = resultBySystem[row.system_id];
    const group = state.groups.find(g => g.name === row.okta_group);
    return `<tr><td><strong>${row.system_id}</strong><br><small>${row.sku}</small></td><td>${row.okta_group}</td><td>${fmt(row.purchased_quantity)}</td><td>${fmt(result?.assigned_active ?? group?.active_members)}</td><td>${fmt(result?.remaining)}</td><td>${fmt(result?.remaining_percent)}</td><td>${result ? badge(result.severity) : '<span class="badge">not run</span>'}</td></tr>`;
  }).join('');

  byId('group-body').innerHTML = state.groups.map(row => `<tr><td><strong>${row.name}</strong></td><td>${fmt(row.active_members)}</td><td>${fmt(row.total_members)}</td><td><a class="inline" href="/api/v1/groups/${encodeURIComponent(row.id)}/users?limit=200" target="_blank">GET members</a></td></tr>`).join('');

  byId('ticket-list').innerHTML = state.tickets.length ? state.tickets.map(ticket => `<article class="ticket"><div><h3>${ticket.subject}</h3><p>${ticket.dedupe_key || 'No dedupe key'} · ${ticket.notes} note(s)</p></div><div>${badge(ticket.status)} ${badge(ticket.priority)}</div></article>`).join('') : '<div class="empty">No tickets. The normal scenario should remain quiet.</div>';

  byId('run-body').innerHTML = state.runs.length ? state.runs.map(run => `<tr><td><code>${run.id.slice(0,18)}…</code></td><td>${run.scenario_name || '—'}</td><td>${badge(run.status)}</td><td>${run.retry_count}</td><td>${run.evidence_path ? `<button class="verify-evidence" data-run="${run.id}">Verify</button>` : '—'}</td></tr>`).join('') : '<tr><td colspan="5" class="empty">No workflow runs yet.</td></tr>';
  document.querySelectorAll('.verify-evidence').forEach(button => button.addEventListener('click', () => verifyEvidence(button.dataset.run)));
}

async function load() {
  state = await api('/lab/state');
  render();
}

async function loadScenarios() {
  const data = await api('/lab/scenarios');
  byId('scenario-select').innerHTML = data.scenarios.map(item => `<option value="${item.name}">${item.title}</option>`).join('');
  syncScenarioSelection();
}

function requestScenarioActivation() {
  const name = byId('scenario-select').value;
  byId('scenario-confirm-name').textContent = name;
  byId('scenario-confirm-current').textContent = state?.scenario?.name || '—';
  const dialog = byId('scenario-confirm-dialog');
  dialog.returnValue = 'cancel';
  dialog.showModal();
}

async function activateScenario(name) {
  const button = byId('activate-scenario');
  button.disabled = true;
  try {
    setStatus(`Scenario ${name} を適用しています…`);
    await api(`/lab/scenarios/${encodeURIComponent(name)}/activate`, {
      method: 'POST',
      body: JSON.stringify({
        confirmation: 'reset-synthetic-state',
        expected_current_scenario: state?.scenario?.name || null,
      }),
    });
    await load();
    setStatus(`Scenario ${name} を適用しました。`, 'success');
  } catch (error) { setStatus(error.message, 'error'); }
  finally { button.disabled = false; }
}

async function runSentinel() {
  const button = byId('run-sentinel');
  button.disabled = true;
  try {
    setStatus('License Capacity Sentinelを実行しています…');
    const latestRun = await api('/workflows/license-capacity-sentinel/run', { method: 'POST', body: JSON.stringify({ triggered_by: 'admin-portal' }) });
    await load();
    const ok = ['succeeded', 'completed_with_errors'].includes(latestRun.status);
    setStatus(`Run ${latestRun.run_id}: ${latestRun.status}`, ok ? 'success' : 'error');
  } catch (error) { setStatus(error.message, 'error'); }
  finally { button.disabled = false; }
}

async function verifyEvidence(runId) {
  try {
    const result = await api(`/lab/evidence/${runId}/verify`);
    setStatus(`Evidence ${runId}: ${result.valid ? 'VALID' : 'INVALID'}`, result.valid ? 'success' : 'error');
  } catch (error) { setStatus(error.message, 'error'); }
}

byId('activate-scenario').addEventListener('click', requestScenarioActivation);
byId('scenario-confirm-dialog').addEventListener('close', event => {
  if (event.target.returnValue === 'confirm') activateScenario(byId('scenario-confirm-name').textContent);
});
byId('run-sentinel').addEventListener('click', runSentinel);
Promise.all([loadScenarios(), load()]).then(() => setStatus('Lab is ready.', 'success')).catch(error => setStatus(error.message, 'error'));
